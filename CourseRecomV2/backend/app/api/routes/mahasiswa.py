import hashlib
import html
import json
from datetime import datetime, timezone
from pathlib import PurePath

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import HTMLResponse, Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.deps import get_db, require_roles
from app.models import AdvisorCourseFeedback, Course, CourseClass, KhsDocument, KrsDocument, OfficialKrsDocument, StudentRecord, StudyPlan, User, KprsRequest, SystemSetting, Room
from app.schemas import KhsConfirm, KhsHistoryEdit, ProfileUpdate, RecommendationItem, StudyPlanSubmit, StudyPlanUpdate, KprsMutation
from app.services.khs_parser import (
    GRADE_POINTS,
    estimate_numeric_grade,
    normalize_historical_khs_data,
    deduplicate_course_entries,
    parse_khs_images,
    parse_khs_pdf,
)
from app.services.recommendation import PASSING_GRADES, _passed, build_recommendation_result, course_scope, is_mandatory_course
from app.services.academic import class_selection_map, earned_credits, khs_gpa, validate_course_selection
from app.services.capacity import (
    CapacityError,
    assert_course_capacity,
    begin_capacity_transaction,
    class_occupancy,
    lock_capacity_courses,
)
from app.services.validation import assert_kprs_period_open, assert_krs_period_open, get_sks_quota
from app.services.official_krs import (
    build_official_krs_pdf,
    build_verification_url,
    create_verification_token,
    verify_token,
)
from app.services.audit import write_audit
from app.services.time_utils import utc_now_naive, utc_isoformat, WIB
from app.services.program_interests import get_program_interest_catalog, normalize_program_name, validate_program_interest

router = APIRouter()
MAX_KHS_BYTES = 20 * 1024 * 1024
MAX_KHS_FILES = 10
MAX_KRS_BYTES = 10 * 1024 * 1024
KHS_IMAGE_EXTENSIONS = {'.bmp', '.jpeg', '.jpg', '.png', '.tif', '.tiff', '.webp'}


@router.get('/mahasiswa/kurikulum')
def get_curriculum(
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    courses = (
        db.query(Course)
        .filter(Course.is_active.is_(True), course_scope(current_user))
        .order_by(Course.semester, Course.code)
        .all()
    )
    curriculum = []
    for course in courses:
        offered_semesters = {
            int(value.strip())
            for value in (course.available_semesters or '').split(',')
            if value.strip().isdigit() and 1 <= int(value.strip()) <= 8
        }
        if not offered_semesters and 1 <= course.semester <= 8:
            offered_semesters.add(course.semester)
        if not offered_semesters:
            continue

        curriculum.append({
            'code': course.code,
            'name': course.name,
            'sks': course.sks,
            'semester': course.semester,
            'available_semesters': ','.join(
                str(semester) for semester in sorted(offered_semesters)
            ),
            'category': course.category,
            'description': course.description or '',
            'prerequisite_text': course.prerequisite_text or '',
            'prerequisite_codes': course.prerequisite_codes or '',
            'day': course.day or '',
            'time': course.time or '',
        })
    return curriculum


@router.get('/mahasiswa/kelas')
def list_parallel_classes(
    semester: int = Query(..., ge=1, le=14),
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    sections = (
        db.query(CourseClass, Course)
        .join(Course, Course.code == CourseClass.course_code)
        .join(Room, Room.code == CourseClass.room)
        .filter(
            Course.is_active.is_(True),
            course_scope(current_user),
            Room.is_active.is_(True),
            CourseClass.semester == str(semester),
        )
        .order_by(CourseClass.course_code, CourseClass.class_name, CourseClass.id)
        .all()
    )
    results = []
    for section, course in sections:
        lecturer = db.query(User).filter(User.id == section.lecturer_id, User.role == 'dosen').first() if section.lecturer_id else None
        occupied = class_occupancy(db, section.id)
        results.append({
            'id': section.id,
            'class_id': section.id,
            'course_code': section.course_code,
            'course_name': course.name,
            'class_name': section.class_name,
            'lecturer_id': section.lecturer_id,
            'lecturer_name': section.lecturer_name or (lecturer.full_name if lecturer else 'Belum ditentukan'),
            'campus': 'Ps-Rebo FT',
            'room': section.room,
            'day': section.day,
            'start_time': section.start_time,
            'end_time': section.end_time,
            'capacity': section.capacity,
            'occupied': occupied,
            'remaining_seats': max(0, section.capacity - occupied),
            'is_full': occupied >= section.capacity,
            'is_open': section.is_open,
            'semester': section.semester,
        })
    return results


def _serialize_document(document: KhsDocument) -> dict:
    data = normalize_historical_khs_data(json.loads(document.parsed_data))
    return {
        'id': document.id,
        'filename': document.filename,
        'status': document.status,
        'created_at': utc_isoformat(document.created_at),
        **data,
    }


@router.post('/mahasiswa/khs/preview')
async def preview_khs(
    file: UploadFile | None = File(None),
    files: list[UploadFile] | None = File(None),
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    uploads = files or ([file] if file else [])
    if not uploads:
        raise HTTPException(status_code=422, detail='Pilih satu PDF atau satu sampai sepuluh gambar KHS.')
    if len(uploads) > MAX_KHS_FILES:
        raise HTTPException(status_code=413, detail='Unggah maksimal 10 gambar halaman KHS sekaligus.')

    filenames = [PurePath(upload.filename or 'khs').name for upload in uploads]
    extensions = [PurePath(name).suffix.lower() for name in filenames]
    is_pdf = extensions == ['.pdf']
    if not is_pdf and (
        any(extension not in KHS_IMAGE_EXTENSIONS for extension in extensions)
        or any(extension == '.pdf' for extension in extensions)
    ):
        raise HTTPException(
            status_code=415,
            detail='Unggah satu PDF atau gambar JPG, PNG, WEBP, TIFF, atau BMP saja.',
        )

    contents = []
    total_size = 0
    for upload in uploads:
        content = await upload.read(MAX_KHS_BYTES - total_size + 1)
        total_size += len(content)
        if total_size > MAX_KHS_BYTES:
            raise HTTPException(status_code=413, detail='Total ukuran dokumen KHS maksimal 20 MB.')
        contents.append(content)

    try:
        parsed = parse_khs_pdf(contents[0]) if is_pdf else parse_khs_images(contents)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    filename = ', '.join(filenames)[:255]
    parsed['metadata']['nim'] = parsed['metadata'].get('nim') or current_user.nim
    parsed['metadata']['full_name'] = parsed['metadata'].get('full_name') or current_user.full_name
    if not parsed['metadata'].get('program_study'):
        parsed['warnings'].append('Program studi tidak terbaca; periksa dan lengkapi sebelum konfirmasi.')
    if parsed['metadata']['nim'] != current_user.nim:
        parsed['warnings'].append('NIM hasil pembacaan berbeda dari akun; koreksi NIM sebelum konfirmasi.')

    document = KhsDocument(
        student_id=current_user.id,
        filename=filename[:255],
        sha256=hashlib.sha256(
            contents[0] if is_pdf else b''.join(
                len(content).to_bytes(8, 'big') + content for content in contents
            )
        ).hexdigest(),
        status='pending',
        parsed_data=json.dumps(parsed, ensure_ascii=False),
        content=(contents[0] if is_pdf else b''.join(
            len(content).to_bytes(8, 'big') + content for content in contents
        )),
        updated_at=utc_now_naive(),
        created_at=utc_now_naive(),
    )
    db.add(document)
    db.flush()
    write_audit(
        db,
        current_user,
        'khs_preview_uploaded',
        'khs_document',
        document.id,
        None,
        {
            'filename': document.filename,
            'sha256': document.sha256,
            'size': len(document.content or b''),
            'file_count': len(uploads),
            'source_type': parsed.get('source_type', 'pdf' if is_pdf else 'image'),
            'status': document.status,
        },
    )
    db.commit()
    db.refresh(document)
    return _serialize_document(document)


@router.get('/mahasiswa/khs')
def list_khs_documents(
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    documents = (
        db.query(KhsDocument)
        .filter(KhsDocument.student_id == current_user.id)
        .order_by(KhsDocument.created_at.desc(), KhsDocument.id.desc())
        .all()
    )
    return [_serialize_document(document) for document in documents]


@router.get('/mahasiswa/khs/{document_id}/file')
def download_khs_file(
    document_id: int,
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    document = db.query(KhsDocument).filter(KhsDocument.id == document_id, KhsDocument.student_id == current_user.id).first()
    if not document or not document.content:
        raise HTTPException(status_code=404, detail='File KHS tidak tersedia.')
    content = document.content
    media_type = 'application/octet-stream'
    if document.filename.casefold().endswith('.pdf'):
        # Older uploads stored each file behind an eight-byte length prefix.
        # Preserve compatibility while returning the original PDF byte-for-byte.
        if len(content) >= 13:
            declared_length = int.from_bytes(content[:8], 'big')
            legacy_pdf = content[8:]
            if declared_length == len(legacy_pdf) and legacy_pdf.startswith(b'%PDF-'):
                content = legacy_pdf
        media_type = 'application/pdf'
    return Response(
        content=content,
        media_type=media_type,
        headers={'Content-Disposition': f'attachment; filename="{document.filename}"'},
    )


@router.delete('/mahasiswa/khs/{document_id}')
def discard_khs_preview(
    document_id: int,
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    document = (
        db.query(KhsDocument)
        .filter(
            KhsDocument.id == document_id,
            KhsDocument.student_id == current_user.id,
            KhsDocument.status == 'pending',
        )
        .first()
    )
    if not document:
        raise HTTPException(status_code=404, detail='Pratinjau KHS tidak ditemukan atau sudah diproses.')
    write_audit(
        db,
        current_user,
        'khs_preview_discarded',
        'khs_document',
        document.id,
        {
            'status': document.status,
            'filename': document.filename,
            'sha256': document.sha256,
        },
        None,
    )
    db.delete(document)
    db.commit()
    return {'status': 'discarded'}


@router.post('/mahasiswa/khs/{document_id}/confirm')
def confirm_khs(
    document_id: int,
    payload: KhsConfirm,
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    document = (
        db.query(KhsDocument)
        .filter(
            KhsDocument.id == document_id,
            KhsDocument.student_id == current_user.id,
            KhsDocument.status == 'pending',
        )
        .first()
    )
    if not document:
        raise HTTPException(status_code=404, detail='Pratinjau KHS tidak ditemukan atau sudah dikonfirmasi.')
    if payload.nim.strip() != current_user.nim:
        raise HTTPException(status_code=422, detail='NIM KHS harus sama dengan NIM akun yang sedang masuk.')
    if not payload.full_name.strip():
        raise HTTPException(status_code=422, detail='Nama mahasiswa wajib diisi.')
    if not payload.courses:
        raise HTTPException(status_code=422, detail='KHS harus memiliki minimal satu mata kuliah.')
    missing_ips = [
        semester for semester in range(1, payload.current_semester + 1)
        if semester not in payload.ip_semesters
    ]
    if missing_ips:
        labels = ', '.join(str(item) for item in missing_ips)
        raise HTTPException(
            status_code=422,
            detail=f'IPS wajib diisi untuk seluruh semester 1 sampai {payload.current_semester}. Semester kosong: {labels}.',
        )
    if any(not 0 <= ips <= 4 for ips in payload.ip_semesters.values()):
        raise HTTPException(status_code=422, detail='IPS setiap semester harus berada di antara 0,00 dan 4,00.')

    cleaned_courses = []
    for course in payload.courses:
        code = course.code.strip().upper()
        grade = course.grade.strip().upper()
        if not code or not course.name.strip():
            raise HTTPException(status_code=422, detail='Kode dan nama mata kuliah wajib diisi.')
        if grade not in GRADE_POINTS:
            raise HTTPException(status_code=422, detail=f'Grade {grade} untuk {code} tidak dikenali.')
        if course.numeric_grade is not None and not 0 <= course.numeric_grade <= 100:
            raise HTTPException(status_code=422, detail=f'Nilai angka {code} harus berada di antara 0 dan 100.')
        cleaned_courses.append({
            'semester': course.semester,
            'code': code,
            'name': course.name.strip(),
            'sks': course.sks,
            'grade': grade,
            'numeric_grade': course.numeric_grade if course.numeric_grade is not None else estimate_numeric_grade(grade),
            'numeric_grade_estimated': course.numeric_grade_estimated or course.numeric_grade is None,
            'grade_point': GRADE_POINTS[grade],
        })

    submitted_program = normalize_program_name(payload.program_study or current_user.program_study or '')
    if not submitted_program:
        raise HTTPException(
            status_code=422,
            detail='Program studi pada KHS tidak dikenali. Periksa data program studi akun/KHS atau hubungi admin akademik.',
        )
    registered_program = normalize_program_name(current_user.program_study or '')
    if registered_program and submitted_program != registered_program:
        raise HTTPException(
            status_code=422,
            detail='Program studi pada KHS berbeda dengan data akun. Minta admin akademik memperbaiki data sebelum konfirmasi.',
        )

    parsed = json.loads(document.parsed_data)
    original_semesters = [
        int(item['semester']) for item in parsed.get('semesters', [])
        if str(item.get('semester', '')).isdigit()
    ]
    original_semester = int(
        parsed.get('metadata', {}).get('current_semester')
        or (max(original_semesters) if original_semesters else 0)
    )
    submitted_latest_semester = max(course['semester'] for course in cleaned_courses)
    if (
        payload.current_semester != original_semester
        or submitted_latest_semester > original_semester
    ):
        raise HTTPException(
            status_code=422,
            detail=f'Semester saat ini harus sama dengan semester terakhir dalam KHS ({original_semester}).',
        )

    cleaned_courses, _ = deduplicate_course_entries(cleaned_courses)
    seen = set()
    for course in cleaned_courses:
        key = (course['semester'], course['code'])
        if key in seen:
            raise HTTPException(
                status_code=422,
                detail=f'Mata kuliah {course["code"]} tercatat lebih dari sekali pada semester {course["semester"]}.',
            )
        seen.add(key)

    latest_semester = payload.current_semester
    ipk = khs_gpa(cleaned_courses, payload.ipk)
    parsed['metadata'] = {
        'nim': payload.nim.strip(),
        'full_name': payload.full_name.strip(),
        'program_study': submitted_program,
        'current_semester': latest_semester,
        'ipk': ipk,
    }
    parsed['courses'] = cleaned_courses
    old_semester_data = {
        item['semester']: item for item in parsed['semesters']
    }
    parsed['semesters'] = [
        {
            'semester': semester,
            'ip_semester': payload.ip_semesters.get(
                semester,
                old_semester_data.get(semester, {}).get('ip_semester'),
            ),
            'courses': [course for course in cleaned_courses if course['semester'] == semester],
        }
        for semester in sorted(
            set(old_semester_data)
            | {course['semester'] for course in cleaned_courses}
        )
    ]

    db.query(StudentRecord).filter(StudentRecord.student_id == current_user.id).delete()
    db.query(KhsDocument).filter(
        KhsDocument.student_id == current_user.id,
        KhsDocument.status == 'confirmed',
    ).update({'status': 'superseded'}, synchronize_session=False)

    for course in cleaned_courses:
        db.add(StudentRecord(
            student_id=current_user.id,
            course_code=course['code'],
            course_name=course['name'],
            semester=course['semester'],
            sks=course['sks'],
            grade=course['grade'],
            numeric_grade=course['numeric_grade'],
            grade_point=course['grade_point'],
            is_passed=course['grade'] in PASSING_GRADES,
        ))
    document.parsed_data = json.dumps(parsed, ensure_ascii=False)
    document.status = 'confirmed'
    document.updated_at = utc_now_naive()
    current_user.semester = latest_semester
    if not registered_program:
        current_user.program_study = submitted_program
    current_user.full_name = payload.full_name.strip()
    current_user.ipk = ipk
    current_user.sks_lulus = earned_credits(cleaned_courses, PASSING_GRADES)
    current_user.sks_sisa = max(settings.total_curriculum_sks - current_user.sks_lulus, 0)
    current_user.kuota_sks = get_sks_quota(current_user.ipk, db)
    write_audit(
        db,
        current_user,
        'khs_confirmed',
        'khs_document',
        document.id,
        {'status': 'pending'},
        {
            'status': 'confirmed',
            'program_study': submitted_program,
            'current_semester': latest_semester,
            'course_count': len(cleaned_courses),
            'passed_course_count': sum(1 for item in cleaned_courses if item['grade'] in PASSING_GRADES),
            'estimated_numeric_grade_count': sum(1 for item in cleaned_courses if item['numeric_grade_estimated']),
            'ipk': current_user.ipk,
            'sks_lulus': current_user.sks_lulus,
        },
    )
    db.commit()
    db.refresh(document)
    return {'status': 'confirmed', 'document': _serialize_document(document)}


@router.patch('/mahasiswa/khs/{document_id}/edit')
def edit_confirmed_khs(
    document_id: int,
    payload: KhsHistoryEdit,
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    document = db.query(KhsDocument).filter(
        KhsDocument.id == document_id,
        KhsDocument.student_id == current_user.id,
        KhsDocument.status == 'confirmed',
    ).first()
    if not document:
        raise HTTPException(status_code=404, detail='Riwayat KHS tidak ditemukan.')

    parsed = normalize_historical_khs_data(json.loads(document.parsed_data))
    courses = parsed.get('courses', [])
    course_by_key = {
        (str(item.get('code', '')).strip().upper(), int(item.get('semester', 0))): item
        for item in courses
    }
    requested_keys = {
        (item.code, item.semester) for item in payload.courses
    }
    unknown_keys = requested_keys - set(course_by_key)
    if unknown_keys:
        labels = ', '.join(f'{code}/S{semester}' for code, semester in sorted(unknown_keys))
        raise HTTPException(status_code=422, detail=f'Mata kuliah tidak ditemukan pada KHS: {labels}.')

    for edit in payload.courses:
        course = course_by_key[(edit.code, edit.semester)]
        course['numeric_grade'] = edit.numeric_grade
        course['numeric_grade_estimated'] = False

    semesters = parsed.get('semesters', [])
    semester_by_number = {
        int(item.get('semester', 0) or 0): item for item in semesters
    }
    unknown_semesters = set(payload.ip_semesters) - set(semester_by_number)
    if unknown_semesters:
        labels = ', '.join(str(item) for item in sorted(unknown_semesters))
        raise HTTPException(status_code=422, detail=f'IPS tidak ditemukan pada riwayat KHS untuk semester: {labels}.')
    for semester_number, value in payload.ip_semesters.items():
        semester_by_number[semester_number]['ip_semester'] = value

    current_semester = int(parsed.get('metadata', {}).get('current_semester', 0) or 0)
    required_ips = [
        semester_by_number.get(number, {}).get('ip_semester')
        for number in range(1, current_semester + 1)
    ]
    if current_semester > 0 and all(value is not None for value in required_ips):
        average = round(sum(float(value) for value in required_ips) / current_semester, 2)
        attempts = [
            {**course, 'grade_point': GRADE_POINTS[course['grade']]}
            for course in courses if course.get('grade') in GRADE_POINTS and course.get('sks')
        ]
        calculated_ipk = khs_gpa(attempts, average)
        if payload.ipk is not None and abs(payload.ipk - calculated_ipk) > 0.01:
            raise HTTPException(
                status_code=422,
                detail=f'IPK harus sesuai dengan riwayat akademik ({calculated_ipk:.2f}).',
            )
        ipk = calculated_ipk
    else:
        ipk = payload.ipk
        if ipk is None:
            ipk = parsed.get('metadata', {}).get('ipk')

    parsed['courses'] = courses
    for semester in semesters:
        semester_number = int(semester.get('semester', 0) or 0)
        semester['courses'] = [
            item for item in courses
            if int(item.get('semester', 0) or 0) == semester_number
        ]
    if ipk is not None:
        parsed.setdefault('metadata', {})['ipk'] = round(float(ipk), 2)
        current_user.ipk = round(float(ipk), 2)
        current_user.kuota_sks = get_sks_quota(current_user.ipk, db)

    document.parsed_data = json.dumps(parsed, ensure_ascii=False)
    document.updated_at = utc_now_naive()
    for record in db.query(StudentRecord).filter(StudentRecord.student_id == current_user.id).all():
        match = course_by_key.get((record.course_code.strip().upper(), int(record.semester or 0)))
        if match:
            record.numeric_grade = match.get('numeric_grade')
    write_audit(
        db,
        current_user,
        'khs_history_edited',
        'khs_document',
        document.id,
        None,
        {
            'edited_course_grades': len(payload.courses),
            'edited_semesters': sorted(payload.ip_semesters),
            'ipk': parsed.get('metadata', {}).get('ipk'),
        },
    )
    db.commit()
    db.refresh(document)
    return {'status': 'updated', 'document': _serialize_document(document)}


@router.get('/mahasiswa/profil')
def get_profile(
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    records = db.query(StudentRecord).filter(StudentRecord.student_id == current_user.id).all()
    latest = (
        db.query(KhsDocument)
        .filter(KhsDocument.student_id == current_user.id, KhsDocument.status == 'confirmed')
        .order_by(KhsDocument.created_at.desc(), KhsDocument.id.desc())
        .first()
    )
    parsed = json.loads(latest.parsed_data) if latest else {}
    metadata = parsed.get('metadata', {})
    passed = [record for record in records if _passed(record)]
    passed_courses = {record.course_code for record in passed}
    latest_attempts = {}
    for record in records:
        if record.course_code not in latest_attempts or (record.semester or 0) > (latest_attempts[record.course_code].semester or 0):
            latest_attempts[record.course_code] = record
    failed_courses = {code for code, record in latest_attempts.items() if not _passed(record)}
    total_sks = earned_credits([
        {
            'code': record.course_code,
            'grade': record.grade,
            'sks': record.sks or 0,
        }
        for record in records
    ], PASSING_GRADES)
    advisor = db.query(User).filter(User.id == current_user.advisor_id, User.role == 'dosen').first() if current_user.advisor_id else None
    return {
        'nim': current_user.nim,
        'full_name': current_user.full_name,
        'program_study': metadata.get('program_study') or current_user.program_study or '',
        'semester': metadata.get('current_semester'),
        'ipk': metadata.get('ipk') if metadata.get('ipk') is not None else current_user.ipk,
        'sks_lulus': total_sks,
        'sks_sisa': max(settings.total_curriculum_sks - total_sks, 0) if latest else None,
        'kuota_sks': get_sks_quota(
            metadata.get('ipk') if metadata.get('ipk') is not None else current_user.ipk,
            db,
        ),
        'interests': current_user.interests,
        'advisor': {
            'nim': advisor.nim,
            'full_name': advisor.full_name,
            'email': advisor.email,
        } if advisor else None,
        'total_sks': total_sks,
        'passed_courses': len(passed_courses),
        'failed_courses': len(failed_courses),
        'taken_courses': [
            {
                'semester': record.semester,
                'code': record.course_code,
                'name': record.course_name,
                'sks': record.sks,
                'grade': record.grade,
                'numeric_grade': record.numeric_grade,
                'grade_point': record.grade_point,
                'passed': _passed(record),
            }
            for record in sorted(records, key=lambda item: (item.semester or 0, item.course_code))
        ],
        'not_taken_course_codes': sorted(
            {code for (code,) in db.query(Course.code).filter(Course.is_active.is_(True)).all()}
            - {record.course_code for record in records}
        ),
        'khs_confirmed': latest is not None,
    }


@router.put('/mahasiswa/profil')
def update_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    try:
        program_study, interests = validate_program_interest(
            current_user.program_study or '',
            payload.interests,
            get_program_interest_catalog(db),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    old_interests = current_user.interests
    current_user.interests = interests
    write_audit(
        db,
        current_user,
        'student_interest_updated',
        'user',
        current_user.id,
        {'interests': old_interests, 'program_study': program_study},
        {'interests': interests, 'program_study': program_study},
    )
    db.commit()
    return {'status': 'updated', 'interests': interests, 'program_study': program_study}


@router.get('/mahasiswa/rekomendasi')
def get_recommendations(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles('mahasiswa')),
):
    return build_recommendation_result(db, current_user)


def _serialize_study_plan(plan: StudyPlan) -> dict:
    courses = json.loads(plan.courses_json)
    for course in courses:
        course['mandatory'] = is_mandatory_course(course, plan.semester)
    return {
        'id': plan.id,
        'semester': plan.semester,
        'courses': courses,
        'status': plan.status,
        'advisor_note': plan.advisor_note,
        'created_at': utc_isoformat(plan.created_at),
        'updated_at': utc_isoformat(plan.updated_at),
    }


def _owned_study_plan(db: Session, plan_id: int, student_id: int) -> StudyPlan:
    plan = db.query(StudyPlan).filter(
        StudyPlan.id == plan_id,
        StudyPlan.student_id == student_id,
    ).first()
    if not plan:
        raise HTTPException(status_code=404, detail='Rencana studi tidak ditemukan.')
    return plan


@router.get('/mahasiswa/rencana-studi')
def list_my_study_plans(
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    plans = (
        db.query(StudyPlan)
        .filter(StudyPlan.student_id == current_user.id)
        .order_by(StudyPlan.created_at.desc(), StudyPlan.id.desc())
        .all()
    )
    serialized = []
    for plan in plans:
        item = _serialize_study_plan(plan)
        item['advisor_feedback'] = [
            {
                'course_code': feedback.course_code,
                'reason': feedback.reason,
                'reviewed_at': utc_isoformat(feedback.created_at),
            }
            for feedback in db.query(AdvisorCourseFeedback)
            .filter(
                AdvisorCourseFeedback.study_plan_id == plan.id,
                AdvisorCourseFeedback.student_id == current_user.id,
            )
            .order_by(AdvisorCourseFeedback.created_at.desc(), AdvisorCourseFeedback.id.desc())
            .all()
        ]
        serialized.append(item)
    return serialized


@router.put('/mahasiswa/rencana-studi/draft')
def save_study_plan_draft(
    payload: StudyPlanSubmit,
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    result = build_recommendation_result(db, current_user)
    if result['status'] != 'ready':
        raise HTTPException(status_code=409, detail=result['message'])
    semester = result['target_semester']
    if db.query(StudyPlan).filter(
        StudyPlan.student_id == current_user.id,
        StudyPlan.semester == semester,
        StudyPlan.status.in_(['pending', 'approved']),
    ).first():
        raise HTTPException(status_code=409, detail='KRS yang sudah diajukan atau disetujui tidak dapat disimpan sebagai draft.')
    try:
        courses = validate_course_selection(
            db,
            current_user,
            payload.course_codes,
            semester,
            payload.class_selections,
            allow_missing_classes=True,
            precomputed_result=result,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    now = utc_now_naive()
    plan = db.query(StudyPlan).filter(
        StudyPlan.student_id == current_user.id,
        StudyPlan.semester == semester,
        StudyPlan.status == 'draft',
    ).order_by(StudyPlan.updated_at.desc()).first()
    previous = json.loads(plan.courses_json) if plan else None
    if plan:
        plan.courses_json = json.dumps(courses, ensure_ascii=False)
        plan.updated_at = now
    else:
        plan = StudyPlan(
            student_id=current_user.id,
            semester=semester,
            courses_json=json.dumps(courses, ensure_ascii=False),
            status='draft',
            advisor_note='',
            created_at=now,
            updated_at=now,
        )
        db.add(plan)
    db.flush()
    write_audit(
        db,
        current_user,
        'study_plan_draft_saved',
        'study_plan',
        plan.id,
        previous,
        {'status': 'draft', 'semester': semester, 'course_codes': [item['code'] for item in courses]},
    )
    db.commit()
    db.refresh(plan)
    return _serialize_study_plan(plan)


@router.get('/mahasiswa/rencana-studi/{plan_id}')
def get_my_study_plan(
    plan_id: int,
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    plan = _owned_study_plan(db, plan_id, current_user.id)
    item = _serialize_study_plan(plan)
    item['advisor_feedback'] = [
        {
            'course_code': feedback.course_code,
            'reason': feedback.reason,
            'reviewed_at': utc_isoformat(feedback.created_at),
        }
        for feedback in db.query(AdvisorCourseFeedback)
        .filter(
            AdvisorCourseFeedback.study_plan_id == plan.id,
            AdvisorCourseFeedback.student_id == current_user.id,
        )
        .order_by(AdvisorCourseFeedback.created_at.desc(), AdvisorCourseFeedback.id.desc())
        .all()
    ]
    return item


@router.patch('/mahasiswa/rencana-studi/{plan_id}')
def update_my_study_plan(
    plan_id: int,
    payload: StudyPlanUpdate,
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    begin_capacity_transaction(db)
    plan = _owned_study_plan(db, plan_id, current_user.id)
    if plan.status == 'approved':
        raise HTTPException(status_code=409, detail='KRS yang sudah disetujui terkunci.')
    if plan.status not in {'draft', 'revision_requested'}:
        raise HTTPException(status_code=409, detail='KRS yang sedang menunggu persetujuan tidak dapat diubah.')

    try:
        saved_courses = json.loads(plan.courses_json)
        saved_selections = class_selection_map(saved_courses)
        saved_selections.update(payload.class_selections)
        selected_selections = {code: saved_selections[code] for code in payload.course_codes if code in saved_selections}
        courses = validate_course_selection(db, current_user, payload.course_codes, plan.semester, selected_selections)
        lock_capacity_courses(db, [course['code'] for course in courses], [int(course['class_id']) for course in courses if course.get('class_id') is not None])
        assert_course_capacity(db, courses)
    except CapacityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    previous_status = plan.status
    previous_codes = [item.get('code') for item in json.loads(plan.courses_json)]
    new_codes = [item['code'] for item in courses]
    plan.courses_json = json.dumps(courses, ensure_ascii=False)
    plan.status = 'draft'
    plan.updated_at = utc_now_naive()
    write_audit(
        db,
        current_user,
        'study_plan_updated',
        'study_plan',
        plan.id,
        {'status': previous_status, 'course_codes': previous_codes},
        {'status': plan.status, 'course_codes': new_codes},
    )
    db.commit()
    db.refresh(plan)
    return _serialize_study_plan(plan)


@router.post('/mahasiswa/kprs', status_code=status.HTTP_201_CREATED)
def submit_kprs(payload: KprsMutation, current_user: User = Depends(require_roles('mahasiswa')), db: Session = Depends(get_db)):
    begin_capacity_transaction(db)
    original = (
        db.query(StudyPlan)
        .with_for_update()
        .filter(
            StudyPlan.id == payload.study_plan_id,
            StudyPlan.student_id == current_user.id,
            StudyPlan.status == 'approved',
        )
        .first()
    )
    if not original:
        raise HTTPException(status_code=404, detail='KRS approved tidak ditemukan.')
    try:
        assert_kprs_period_open(db)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if db.query(KprsRequest).filter(
        KprsRequest.student_id == current_user.id,
        KprsRequest.status == 'pending',
    ).first():
        raise HTTPException(status_code=409, detail='Masih ada pengajuan KPRS aktif.')
    before = json.loads(original.courses_json)
    codes = [code.strip().upper() for code in payload.course_codes]
    requested_selections = class_selection_map(before)
    requested_selections.update(payload.class_selections)
    requested_selections = {code: requested_selections[code] for code in codes if code in requested_selections}
    same_courses = {item.get('code') for item in before} == set(codes)
    same_classes = class_selection_map(before) == requested_selections
    if same_courses and same_classes:
        raise HTTPException(status_code=422, detail='Perubahan KPRS harus berbeda dari KRS sebelumnya.')
    try:
        courses = validate_course_selection(db, current_user, codes, original.semester, requested_selections)
        lock_capacity_courses(db, [course['code'] for course in courses], [int(course['class_id']) for course in courses if course.get('class_id') is not None])
        assert_course_capacity(db, courses, exclude_plan_id=original.id)
    except CapacityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    now = utc_now_naive()
    request = KprsRequest(
        student_id=current_user.id,
        study_plan_id=original.id,
        before_json=json.dumps(before, ensure_ascii=False),
        after_json=json.dumps(courses, ensure_ascii=False),
        reason=payload.reason,
        status='pending',
        created_at=now,
        updated_at=now,
    )
    db.add(request)
    db.flush()
    write_audit(
        db,
        current_user,
        'kprs_submitted',
        'kprs_request',
        request.id,
        {'study_plan_id': original.id, 'course_codes': [item.get('code') for item in before]},
        {
            'study_plan_id': original.id,
            'status': 'pending',
            'reason': payload.reason,
            'course_codes': [item.get('code') for item in courses],
        },
    )
    db.commit()
    db.refresh(request)
    return {'id': request.id, 'status': request.status, 'before': before, 'after': courses}


@router.get('/mahasiswa/kprs')
def list_kprs(current_user: User = Depends(require_roles('mahasiswa')), db: Session = Depends(get_db)):
    return [{
        'id': item.id,
        'study_plan_id': item.study_plan_id,
        'before': json.loads(item.before_json),
        'after': json.loads(item.after_json),
        'reason': item.reason,
        'status': item.status,
        'reviewer_note': item.reviewer_note,
        'created_at': utc_isoformat(item.created_at),
        'updated_at': utc_isoformat(item.updated_at),
    } for item in db.query(KprsRequest).filter(KprsRequest.student_id == current_user.id).order_by(KprsRequest.created_at.desc()).all()]


@router.delete('/mahasiswa/kprs/{request_id}', status_code=status.HTTP_204_NO_CONTENT)
def cancel_kprs(
    request_id: int,
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    begin_capacity_transaction(db)
    request = db.query(KprsRequest).filter(
        KprsRequest.id == request_id,
        KprsRequest.student_id == current_user.id,
        KprsRequest.status == 'pending',
    ).with_for_update().first()
    if not request:
        raise HTTPException(status_code=404, detail='Pengajuan KPRS pending tidak ditemukan.')
    request.status = 'cancelled'
    request.updated_at = utc_now_naive()
    write_audit(
        db,
        current_user,
        'kprs_cancelled',
        'kprs_request',
        request.id,
        {'status': 'pending'},
        {'status': 'cancelled'},
    )
    db.commit()


@router.post('/mahasiswa/rencana-studi/{plan_id}/submit')
def resubmit_my_study_plan(
    plan_id: int,
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    begin_capacity_transaction(db)
    try:
        assert_krs_period_open(db)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    plan = (
        db.query(StudyPlan)
        .with_for_update()
        .filter(StudyPlan.id == plan_id, StudyPlan.student_id == current_user.id)
        .first()
    )
    if not plan:
        raise HTTPException(status_code=404, detail='Rencana studi tidak ditemukan.')
    if plan.status not in {'draft', 'revision_requested'}:
        raise HTTPException(status_code=409, detail='KRS hanya dapat diajukan dari draft atau revisi.')
    if current_user.advisor_id is None:
        raise HTTPException(status_code=409, detail='Mahasiswa belum memiliki Dosen Pembimbing Akademik.')
    if db.query(StudyPlan).filter(
        StudyPlan.student_id == current_user.id,
        StudyPlan.status == 'pending',
        StudyPlan.id != plan.id,
    ).first():
        raise HTTPException(status_code=409, detail='Masih ada KRS menunggu persetujuan.')
    try:
        saved_courses = json.loads(plan.courses_json)
        courses = validate_course_selection(
            db,
            current_user,
            [item['code'] for item in saved_courses],
            plan.semester,
            class_selection_map(saved_courses),
        )
        lock_capacity_courses(db, [course['code'] for course in courses], [int(course['class_id']) for course in courses if course.get('class_id') is not None])
        assert_course_capacity(db, courses)
    except CapacityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except (KeyError, TypeError, json.JSONDecodeError, ValueError) as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=f'KRS tidak lagi valid: {exc}') from exc
    previous_status = plan.status
    plan.status = 'pending'
    plan.advisor_note = ''
    plan.updated_at = utc_now_naive()
    write_audit(
        db,
        current_user,
        'study_plan_resubmitted',
        'study_plan',
        plan.id,
        {'status': previous_status, 'course_codes': [item.get('code') for item in json.loads(plan.courses_json)]},
        {'status': 'pending'},
    )
    db.commit()
    db.refresh(plan)
    return _serialize_study_plan(plan)


@router.delete('/mahasiswa/rencana-studi/{plan_id}', status_code=204)
def delete_my_study_plan(
    plan_id: int,
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    plan = _owned_study_plan(db, plan_id, current_user.id)
    if plan.status not in {'draft', 'revision_requested'}:
        raise HTTPException(status_code=409, detail='KRS draft atau hasil revisi saja yang dapat dihapus.')
    if db.query(AdvisorCourseFeedback.id).filter(
        AdvisorCourseFeedback.study_plan_id == plan.id,
    ).first():
        raise HTTPException(
            status_code=409,
            detail='Rencana studi yang sudah memiliki catatan revisi Dosen PA tidak dapat dihapus agar riwayat evaluasi tetap tersimpan. Perbarui mata kuliah lalu ajukan kembali.',
        )
    write_audit(
        db,
        current_user,
        'study_plan_deleted',
        'study_plan',
        plan.id,
        {'status': plan.status, 'semester': plan.semester, 'course_codes': [item.get('code') for item in json.loads(plan.courses_json)]},
        None,
    )
    db.query(KrsDocument).filter(KrsDocument.study_plan_id == plan.id).delete(synchronize_session=False)
    db.delete(plan)
    db.commit()


@router.post('/mahasiswa/krs/dokumen', status_code=status.HTTP_201_CREATED)
async def upload_krs_document(
    file: UploadFile = File(...),
    plan_id: int | None = Form(None),
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    filename = PurePath(file.filename or 'rencana-studi.pdf').name
    if not filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=415, detail='Dokumen KRS harus berformat PDF.')
    content = await file.read(MAX_KRS_BYTES + 1)
    if len(content) > MAX_KRS_BYTES:
        raise HTTPException(status_code=413, detail='Dokumen KRS maksimal 10 MB.')
    if len(content) < 5 or not content.startswith(b'%PDF-'):
        raise HTTPException(status_code=422, detail='Isi berkas bukan PDF yang valid.')
    if plan_id is not None:
        _owned_study_plan(db, plan_id, current_user.id)

    document = KrsDocument(
        student_id=current_user.id,
        study_plan_id=plan_id,
        filename=filename[:255],
        content_type='application/pdf',
        sha256=hashlib.sha256(content).hexdigest(),
        size=len(content),
        content=content,
        created_at=utc_now_naive(),
    )
    db.add(document)
    db.flush()
    write_audit(
        db,
        current_user,
        'krs_document_uploaded',
        'krs_document',
        document.id,
        None,
        {
            'filename': document.filename,
            'sha256': document.sha256,
            'size': document.size,
            'content_type': document.content_type,
            'study_plan_id': document.study_plan_id,
        },
    )
    db.commit()
    db.refresh(document)
    return {
        'id': document.id,
        'filename': document.filename,
        'size': document.size,
        'sha256': document.sha256,
        'created_at': utc_isoformat(document.created_at),
    }


@router.get('/mahasiswa/krs/dokumen/{document_id}')
def download_my_krs_document(
    document_id: int,
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    document = db.query(KrsDocument).filter(
        KrsDocument.id == document_id,
        KrsDocument.student_id == current_user.id,
    ).first()
    if not document:
        raise HTTPException(status_code=404, detail='Dokumen KRS tidak ditemukan.')
    return Response(
        content=document.content,
        media_type='application/pdf',
        headers={'Content-Disposition': f'attachment; filename="{document.filename}"'},
    )


@router.delete('/mahasiswa/krs/dokumen/{document_id}', status_code=204)
def delete_my_krs_document(
    document_id: int,
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    document = db.query(KrsDocument).filter(
        KrsDocument.id == document_id,
        KrsDocument.student_id == current_user.id,
    ).first()
    if not document:
        raise HTTPException(status_code=404, detail='Dokumen KRS tidak ditemukan.')
    if document.study_plan_id:
        plan = db.query(StudyPlan).filter(StudyPlan.id == document.study_plan_id).first()
        if plan and plan.status == 'approved':
            raise HTTPException(status_code=409, detail='Dokumen KRS yang sudah disetujui tidak dapat dihapus.')
    write_audit(
        db,
        current_user,
        'krs_document_deleted',
        'krs_document',
        document.id,
        {
            'filename': document.filename,
            'sha256': document.sha256,
            'size': document.size,
            'study_plan_id': document.study_plan_id,
        },
        None,
    )
    db.delete(document)
    db.commit()


@router.post('/mahasiswa/rencana-studi', status_code=status.HTTP_201_CREATED)
def submit_study_plan(
    payload: StudyPlanSubmit,
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    begin_capacity_transaction(db)
    try:
        assert_krs_period_open(db)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if current_user.advisor_id is None:
        raise HTTPException(status_code=409, detail='Mahasiswa belum memiliki Dosen Pembimbing Akademik.')
    if db.query(StudyPlan).filter(
        StudyPlan.student_id == current_user.id,
        StudyPlan.status == 'pending',
    ).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='Rencana studi masih menunggu review dosen PA.',
        )

    result = build_recommendation_result(db, current_user)
    if result['status'] != 'ready':
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=result['message'])
    approved_plan = db.query(StudyPlan).filter(
        StudyPlan.student_id == current_user.id,
        StudyPlan.semester == result['target_semester'],
        StudyPlan.status == 'approved',
    ).first()
    if approved_plan:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='KRS sudah disetujui dan tidak dapat diubah.',
        )
    try:
        courses = validate_course_selection(
            db,
            current_user,
            payload.course_codes,
            result['target_semester'],
            payload.class_selections,
        )
        lock_capacity_courses(db, [course['code'] for course in courses], [int(course['class_id']) for course in courses if course.get('class_id') is not None])
        assert_course_capacity(db, courses)
    except CapacityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    now = utc_now_naive()
    plan = StudyPlan(
        student_id=current_user.id,
        semester=result['target_semester'],
        courses_json=json.dumps(courses, ensure_ascii=False),
        status='pending',
        advisor_note='',
        created_at=now,
        updated_at=now,
    )
    db.add(plan)
    try:
        db.flush()
        write_audit(
            db,
            current_user,
            'study_plan_submitted',
            'study_plan',
            plan.id,
            None,
            {
                'status': 'pending',
                'semester': plan.semester,
                'course_codes': [item['code'] for item in courses],
                'total_sks': sum(int(item.get('sks', 0) or 0) for item in courses),
            },
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='Rencana studi masih menunggu review dosen PA.',
        ) from exc
    db.refresh(plan)
    return _serialize_study_plan(plan)


@router.get('/rekomendasi', response_model=list[RecommendationItem])
def list_recommendations(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles('mahasiswa')),
):
    result = build_recommendation_result(db, current_user)
    return result['recommendations']


@router.get('/mahasiswa/rencana-studi/{plan_id}/pdf-resmi')
def download_official_krs(
    plan_id: int,
    request: Request,
    inline: bool = Query(default=False),
    current_user: User = Depends(require_roles('mahasiswa')),
    db: Session = Depends(get_db),
):
    plan = _owned_study_plan(db, plan_id, current_user.id)
    if plan.status != 'approved':
        raise HTTPException(status_code=409, detail='PDF resmi hanya tersedia setelah KRS disetujui.')

    issued = db.query(OfficialKrsDocument).filter(
        OfficialKrsDocument.study_plan_id == plan.id
    ).first()
    courses = json.loads(plan.courses_json)
    canonical = json.dumps({
        'format_version': 3,
        'plan_id': plan.id,
        'student_id': current_user.id,
        'status': plan.status,
        'semester': plan.semester,
        'courses': courses,
    }, sort_keys=True, separators=(',', ':'))
    canonical_hash = hashlib.sha256(canonical.encode()).hexdigest()
    if issued:
        payload = verify_token(issued.verification_token)
        if (
            payload is None
            or payload.get('sha256') != canonical_hash
            or issued.sha256 != hashlib.sha256(issued.content).hexdigest()
        ):
            db.delete(issued)
            db.commit()
            issued = None
    if issued:
        return Response(content=issued.content, media_type='application/pdf', headers={
            'Content-Disposition': f'{"inline" if inline else "attachment"}; filename="KRS-{current_user.nim}-{plan.id}.pdf"',
            'Content-Security-Policy': "default-src 'none'; frame-ancestors 'self'",
            'X-Frame-Options': 'SAMEORIGIN',
            'X-Document-SHA256': issued.sha256,
        })

    token = create_verification_token(plan.id, current_user.id, canonical_hash)
    try:
        verification_url = build_verification_url(str(request.base_url), token)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    academic_year_setting = db.query(SystemSetting).filter(
        SystemSetting.key == 'active_academic_year'
    ).first()
    academic_year = academic_year_setting.value if academic_year_setting else ''
    if not academic_year:
        current_year = datetime.now(WIB).year
        academic_year = f'{current_year}/{current_year + 1}'
    term_label = 'Ganjil' if int(plan.semester) % 2 else 'Genap'
    academic_term = f'Semester {term_label} {academic_year} (Semester ke-{plan.semester})'
    advisor = db.query(User).filter(
        User.id == current_user.advisor_id,
        User.role == 'dosen',
    ).first() if current_user.advisor_id else None
    now_wib = datetime.now(WIB)
    months_id = [
        'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
        'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember',
    ]
    issue_date = f'Jakarta, {now_wib.day} {months_id[now_wib.month - 1]} {now_wib.year}'
    content, content_hash = build_official_krs_pdf(
        current_user.nim,
        current_user.full_name,
        plan.id,
        plan.semester,
        courses,
        verification_url,
        program_study=current_user.program_study or '',
        faculty_name='Fakultas Teknologi Industri dan Informatika',
        academic_term=academic_term,
        advisor_name=advisor.full_name if advisor else '',
        advisor_nim=advisor.nim if advisor else '',
        issue_date=issue_date,
    )
    issued = OfficialKrsDocument(
        study_plan_id=plan.id,
        student_id=current_user.id,
        sha256=content_hash,
        verification_token=token,
        content=content,
        issued_at=utc_now_naive(),
    )
    db.add(issued)
    write_audit(db, current_user, 'official_krs_issued', 'study_plan', plan.id, None, {'sha256': content_hash})
    db.commit()
    return Response(content=content, media_type='application/pdf', headers={
        'Content-Disposition': f'{"inline" if inline else "attachment"}; filename="KRS-{current_user.nim}-{plan.id}.pdf"',
        'Content-Security-Policy': "default-src 'none'; frame-ancestors 'self'",
        'X-Frame-Options': 'SAMEORIGIN',
        'X-Document-SHA256': content_hash,
    })


def _krs_verification_html(*, valid: bool, title: str, message: str, plan_id: int | None = None, semester: int | None = None, issued_at: str = '', document_hash: str = '') -> HTMLResponse:
    safe_title = html.escape(title)
    safe_message = html.escape(message)
    details = ''
    if valid:
        details = f"""
        <section class="details">
          <div><small>Nomor KRS</small><strong>#{html.escape(str(plan_id))}</strong></div>
          <div><small>Semester</small><strong>Semester ke-{html.escape(str(semester))}</strong></div>
          <div class="wide"><small>Waktu diterbitkan</small><strong>{html.escape(issued_at)}</strong></div>
        </section>
        <section class="hash">
          <div class="hash-title">Sidik digital dokumen <span>SHA-256 · VALID</span></div>
          <code id="documentHash">{html.escape(document_hash)}</code>
          <button type="button" onclick="copyHash()">Salin kode verifikasi</button>
          <p id="copyFeedback" aria-live="polite"></p>
        </section>
        """
    page = f"""<!doctype html>
<html lang="id"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#0b625e"><meta name="description" content="Verifikasi dokumen KRS UHAMKA melalui CourseRecom">
<title>{safe_title} · CourseRecom</title>
<style>
:root{{color-scheme:light;--ink:#173746;--muted:#627984;--line:#dce7eb;--teal:#0b716b}}
*{{box-sizing:border-box}}body{{margin:0;min-height:100vh;padding:24px 14px calc(24px + env(safe-area-inset-bottom));display:grid;place-items:center;background:radial-gradient(circle at top,#e0f1ef,#f3f7f8 65%);color:var(--ink);font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif}}
.shell{{width:min(100%,540px)}}.brand{{display:flex;align-items:center;gap:11px;margin:0 0 16px 2px}}.mark{{width:43px;height:43px;border-radius:13px;display:grid;place-items:center;background:#0b625e;color:white;font-size:21px;font-weight:800}}.brand strong{{display:block;font-size:15px}}.brand small{{display:block;color:var(--muted);font-size:12px;margin-top:3px}}
.card{{overflow:hidden;background:white;border:1px solid var(--line);border-radius:21px;box-shadow:0 18px 55px #173a4a12}}.stripe{{height:7px;background:{'#15966d' if valid else '#bd4141'}}}.body{{padding:clamp(22px,6vw,36px)}}.icon{{width:64px;height:64px;border-radius:50%;display:grid;place-items:center;margin-bottom:19px;background:{'#e5f6ee' if valid else '#fff0ef'};color:{'#16835d' if valid else '#b33a3a'};font-size:34px;font-weight:800}}.eyebrow{{font-size:11px;letter-spacing:.13em;color:var(--muted);font-weight:800;text-transform:uppercase}}h1{{margin:8px 0 10px;font-size:clamp(24px,6vw,31px);line-height:1.18;letter-spacing:-.03em}}.message{{margin:0;color:var(--muted);font-size:15px;line-height:1.65}}.notice{{display:flex;gap:10px;margin-top:21px;padding:13px;border-radius:12px;border:1px solid {('#cde9dc' if valid else '#f0d6d4')};background:{('#f2faf6' if valid else '#fff7f6')};color:{('#28664f' if valid else '#8f3939')};font-size:13px;line-height:1.5}}.notice b{{display:block;margin-bottom:2px}}.details{{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:20px}}.details div{{min-width:0;padding:13px;border:1px solid var(--line);border-radius:11px;background:#fbfdfe}}.details .wide{{grid-column:1/-1}}small{{color:var(--muted)}}.details strong{{display:block;margin-top:5px;font-size:14px;overflow-wrap:anywhere}}.hash{{margin-top:12px;padding:14px;border:1px solid var(--line);border-radius:12px;background:#f8fbfc}}.hash-title{{font-size:12px;font-weight:750;margin-bottom:9px}}.hash-title span{{float:right;color:#16835d;font-size:10px}}code{{display:block;overflow-wrap:anywhere;word-break:break-word;background:#edf3f5;padding:11px;border-radius:8px;font-size:11px;line-height:1.6;color:#284956}}button{{min-height:42px;margin-top:11px;padding:0 15px;border:0;border-radius:9px;background:var(--teal);color:white;font-weight:700;cursor:pointer}}button:focus-visible{{outline:3px solid #eca83f;outline-offset:3px}}#copyFeedback{{min-height:15px;font-size:11px;color:var(--muted);margin:5px 0 0}}footer{{padding:16px 22px;border-top:1px solid var(--line);text-align:center;color:var(--muted);font-size:11px;line-height:1.6}}
@media(max-width:420px){{.body{{padding:23px 18px}}.details{{grid-template-columns:1fr}}.details .wide{{grid-column:auto}}.hash-title span{{float:none;display:block;margin-top:4px}}}}
</style></head>
<body><main class="shell">
<header class="brand"><div class="mark">C</div><div><strong>CourseRecom</strong><small>Universitas Muhammadiyah Prof. Dr. HAMKA</small></div></header>
<article class="card"><div class="stripe"></div><div class="body">
<div class="icon">{'&#10003;' if valid else '&#33;'}</div>
<div class="eyebrow">Pemeriksaan dokumen akademik</div><h1>{safe_title}</h1><p class="message">{safe_message}</p>
<div class="notice"><span>{'&#128274;' if valid else '&#9888;'}</span><div><b>{'DOKUMEN VALID' if valid else 'DOKUMEN TIDAK VALID'}</b>{'Dokumen cocok dengan salinan resmi yang diterbitkan CourseRecom.' if valid else 'Jangan gunakan dokumen ini sebagai KRS resmi. Hubungi Bagian Akademik atau administrator.'}</div></div>
{details}
</div><footer>Halaman ini memeriksa status dan integritas dokumen KRS melalui CourseRecom.<br>Validasi QR tidak menampilkan data pribadi mahasiswa.</footer></article>
</main>
<script>
async function copyHash(){{const value=document.getElementById('documentHash')?.textContent||'';const feedback=document.getElementById('copyFeedback');try{{if(navigator.clipboard&&window.isSecureContext)await navigator.clipboard.writeText(value);else{{const field=document.createElement('textarea');field.value=value;field.setAttribute('readonly','');field.style.position='fixed';field.style.opacity='0';document.body.appendChild(field);field.select();const ok=document.execCommand('copy');field.remove();if(!ok)throw new Error('copy failed')}}feedback.textContent='Kode SHA-256 berhasil disalin.'}}catch(_){{feedback.textContent='Salin kode secara manual dari kolom di atas.'}}}}
</script></body></html>"""
    return HTMLResponse(page, status_code=200 if valid else 404)


@router.get('/krs/verify/{token}')
def verify_official_krs(token: str, request: Request, db: Session = Depends(get_db)):
    wants_html = 'text/html' in request.headers.get('accept', '').lower()

    def invalid_response(message: str):
        if wants_html:
            return _krs_verification_html(valid=False, title='Dokumen KRS tidak valid', message=message)
        raise HTTPException(status_code=404, detail=message)

    payload = verify_token(token)
    if payload is None:
        return invalid_response('Kode verifikasi tidak ditemukan atau sudah diubah.')
    plan = db.query(StudyPlan).filter(StudyPlan.id == payload['plan']).first()
    issued = db.query(OfficialKrsDocument).filter(
        OfficialKrsDocument.study_plan_id == payload['plan'],
        OfficialKrsDocument.verification_token == token,
    ).first()
    if not plan or plan.status != 'approved' or not issued or plan.student_id != payload['student']:
        return invalid_response('Dokumen tidak ditemukan, belum disetujui, atau sudah tidak aktif.')
    if not _official_krs_is_current(plan, issued, payload):
        return invalid_response('Dokumen ini bukan versi KRS terbaru sehingga tidak dapat dinyatakan valid.')

    if not wants_html:
        return {
            'valid': True,
            'plan_id': plan.id,
            'status': plan.status,
            'document_sha256': issued.sha256,
            'issued_at': utc_isoformat(issued.issued_at),
        }

    issued_at = issued.issued_at
    if issued_at.tzinfo is None:
        issued_at = issued_at.replace(tzinfo=timezone.utc)
    issued_at_wib = issued_at.astimezone(WIB).strftime('%d %B %Y, %H.%M WIB')
    return _krs_verification_html(
        valid=True,
        title='Dokumen KRS terverifikasi',
        message='Kode QR dan sidik digital dokumen cocok dengan KRS yang tercatat pada sistem.',
        plan_id=plan.id,
        semester=plan.semester,
        issued_at=issued_at_wib,
        document_hash=issued.sha256,
    )


@router.post('/krs/verify/{token}/document')
async def verify_official_krs_document(
    token: str,
    document: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    payload = verify_token(token)
    if payload is None:
        raise HTTPException(status_code=404, detail='Kode verifikasi tidak valid.')
    issued = db.query(OfficialKrsDocument).filter(
        OfficialKrsDocument.study_plan_id == payload['plan'],
        OfficialKrsDocument.verification_token == token,
    ).first()
    plan = db.query(StudyPlan).filter(StudyPlan.id == payload['plan']).first()
    if not issued or not plan or plan.status != 'approved' or plan.student_id != payload['student']:
        raise HTTPException(status_code=404, detail='Dokumen KRS tidak valid atau sudah tidak aktif.')
    if not _official_krs_is_current(plan, issued, payload):
        raise HTTPException(status_code=404, detail='Dokumen KRS sudah tidak merupakan versi terbaru.')

    content = await document.read(MAX_KRS_BYTES + 1)
    if len(content) > MAX_KRS_BYTES:
        raise HTTPException(status_code=413, detail='Ukuran dokumen melebihi batas yang diizinkan.')
    actual_hash = hashlib.sha256(content).hexdigest()
    if actual_hash != issued.sha256 or actual_hash != hashlib.sha256(issued.content).hexdigest():
        return {'valid': False, 'document_sha256': actual_hash}
    return {'valid': True, 'document_sha256': actual_hash}


def _official_krs_is_current(plan: StudyPlan, issued: OfficialKrsDocument, payload: dict) -> bool:
    if (
        payload.get('plan') != plan.id
        or payload.get('student') != plan.student_id
        or payload.get('sha256') is None
    ):
        return False
    canonical = json.dumps({
        'format_version': 3,
        'plan_id': plan.id,
        'student_id': plan.student_id,
        'status': plan.status,
        'semester': plan.semester,
        'courses': json.loads(plan.courses_json),
    }, sort_keys=True, separators=(',', ':'))
    return (
        payload['sha256'] == hashlib.sha256(canonical.encode()).hexdigest()
        and issued.sha256 == hashlib.sha256(issued.content).hexdigest()
    )
