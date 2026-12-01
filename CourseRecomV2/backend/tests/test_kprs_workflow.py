import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.deps import create_access_token, get_password_hash
from app.main import app
from app.models import AdvisorCourseFeedback, AuditLog, Course, KhsDocument, KprsRequest, StudentRecord, StudyPlan, SystemSetting, User


def test_kprs_revalidates_reserves_capacity_and_releases_cancelled_seats(monkeypatch):
    suffix = uuid4().hex[:8].upper()
    advisor_nim = 'ADV' + suffix
    student_a_nim = 'KPA' + suffix
    student_b_nim = 'KPB' + suffix
    original_code = 'KP' + suffix + 'A'
    replacement_code = 'KP' + suffix + 'B'
    mandatory_code = 'KP' + suffix + 'M'
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    db = SessionLocal()
    advisor = User(
        nim=advisor_nim,
        full_name='Dosen KPRS Uji',
        role='dosen',
        password_hash=get_password_hash('advisor-password'),
    )
    student_a = User(
        nim=student_a_nim,
        full_name='Mahasiswa KPRS A',
        role='mahasiswa',
        password_hash=get_password_hash('student-password'),
        semester=2,
        ipk=3.2,
    )
    student_b = User(
        nim=student_b_nim,
        full_name='Mahasiswa KPRS B',
        role='mahasiswa',
        password_hash=get_password_hash('student-password'),
        semester=2,
        ipk=3.2,
    )
    db.add_all([advisor, student_a, student_b])
    db.flush()
    student_a.advisor_id = advisor.id
    student_b.advisor_id = advisor.id
    db.add_all([
        Course(
            code=original_code,
            name='Mata Kuliah Awal',
            sks=3,
            semester=3,
            available_semesters='3',
            category='Pilihan',
            capacity=40,
            is_active=True,
        ),
        Course(
            code=replacement_code,
            name='Mata Kuliah Pengganti',
            sks=3,
            semester=3,
            available_semesters='3',
            category='Pilihan',
            capacity=1,
            prerequisite_codes='',
            is_active=True,
        ),
        Course(
            code=mandatory_code,
            name='Mata Kuliah Wajib Semester',
            sks=3,
            semester=3,
            available_semesters='3',
            category='Wajib',
            capacity=40,
            prerequisite_codes='',
            is_active=True,
        ),
    ])
    db.flush()
    for student in (student_a, student_b):
        db.add(KhsDocument(
            student_id=student.id,
            filename='riwayat.json',
            sha256=uuid4().hex * 2,
            status='confirmed',
            parsed_data='{"metadata":{"current_semester":2,"ipk":3.2}}',
            created_at=now,
            updated_at=now,
        ))
    def _course_item(course, mandatory=False):
        return {
            'code': course.code,
            'name': course.name,
            'sks': course.sks,
            'category': course.category,
            'description': course.description or '',
            'semester': 3,
            'mandatory': mandatory,
            'valid': True,
            'class_id': None,
            'schedule': '',
        }

    def _recommendation_result(session, student):
        mandatory_course = session.query(Course).filter(Course.code == mandatory_code).one()
        original_course = session.query(Course).filter(Course.code == original_code).one()
        replacement_course = session.query(Course).filter(Course.code == replacement_code).one()
        recommendations = [_course_item(original_course)]
        rejected = []
        if replacement_course.prerequisite_codes:
            rejected.append({
                **_course_item(replacement_course),
                'valid': False,
                'reason_block': 'Prasyarat belum lulus: ' + replacement_course.prerequisite_codes,
            })
        else:
            recommendations.append(_course_item(replacement_course))
        return {
            'status': 'ready',
            'target_semester': 3,
            'profile': {'kuota_sks': 20},
            'recommendations': recommendations,
            'mandatory_courses': [_course_item(mandatory_course, mandatory=True)],
            'rejected': rejected,
        }

    from app.api.routes import mahasiswa as mahasiswa_routes
    from app.services import academic

    monkeypatch.setattr(academic, 'build_recommendation_result', _recommendation_result)
    monkeypatch.setattr(mahasiswa_routes, 'build_recommendation_result', _recommendation_result)

    original_plan = StudyPlan(
        student_id=student_a.id,
        semester=3,
        courses_json=json.dumps([
            _course_item(db.query(Course).filter(Course.code == mandatory_code).one(), mandatory=True),
            _course_item(db.query(Course).filter(Course.code == original_code).one()),
        ]),
        status='approved',
        advisor_note='',
        created_at=now,
        updated_at=now,
    )
    db.add(original_plan)
    start = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    end = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    db.add_all([
        SystemSetting(key='kprs_period_start', value=start, updated_at=now),
        SystemSetting(key='kprs_period_end', value=end, updated_at=now),
    ])
    db.commit()
    student_a_id = student_a.id
    student_b_id = student_b.id
    plan_id = original_plan.id
    advisor_id = advisor.id
    db.close()

    client = TestClient(app)
    student_a_headers = {
        'Authorization': 'Bearer ' + create_access_token(student_a_nim, 'mahasiswa'),
    }
    student_b_headers = {
        'Authorization': 'Bearer ' + create_access_token(student_b_nim, 'mahasiswa'),
    }
    advisor_headers = {
        'Authorization': 'Bearer ' + create_access_token(advisor_nim, 'dosen'),
    }

    try:
        omitted_mandatory = client.post(
            '/api/mahasiswa/kprs',
            headers=student_a_headers,
            json={
                'study_plan_id': plan_id,
                'course_codes': [replacement_code],
                'reason': 'Perubahan jadwal kuliah',
            },
        )
        assert omitted_mandatory.status_code == 422, omitted_mandatory.text
        assert 'mata kuliah wajib' in omitted_mandatory.json()['detail'].lower()

        submitted = client.post(
            '/api/mahasiswa/kprs',
            headers=student_a_headers,
            json={
                'study_plan_id': plan_id,
                'course_codes': [mandatory_code, replacement_code],
                'reason': 'Perubahan jadwal kuliah',
            },
        )
        assert submitted.status_code == 201, submitted.text
        request_id = submitted.json()['id']
        db = SessionLocal()
        submitted_audit = db.query(AuditLog).filter(
            AuditLog.actor_id == student_a_id,
            AuditLog.action == 'kprs_submitted',
            AuditLog.entity_id == str(request_id),
        ).one()
        assert replacement_code in submitted_audit.new_value
        db.close()

        db = SessionLocal()
        replacement = db.query(Course).filter(Course.code == replacement_code).one()
        replacement.prerequisite_codes = 'NOTPASSED'
        db.commit()
        db.close()
        stale_approval = client.put(
            f'/api/dosen/kprs/{request_id}',
            headers=advisor_headers,
            json={'status': 'approved', 'note': 'Perlu validasi ulang.'},
        )
        assert stale_approval.status_code == 409

        db = SessionLocal()
        replacement = db.query(Course).filter(Course.code == replacement_code).one()
        replacement.prerequisite_codes = ''
        db.commit()
        db.close()
        while_reserved = client.post(
            '/api/mahasiswa/rencana-studi',
            headers=student_b_headers,
            json={'course_codes': [mandatory_code, replacement_code]},
        )
        assert while_reserved.status_code == 409

        cancelled = client.delete(
            f'/api/mahasiswa/kprs/{request_id}',
            headers=student_a_headers,
        )
        assert cancelled.status_code == 204
        db = SessionLocal()
        cancelled_audit = db.query(AuditLog).filter(
            AuditLog.actor_id == student_a_id,
            AuditLog.action == 'kprs_cancelled',
            AuditLog.entity_id == str(request_id),
        ).one()
        assert '"cancelled"' in cancelled_audit.new_value
        db.close()
        student_b_plan = client.post(
            '/api/mahasiswa/rencana-studi',
            headers=student_b_headers,
            json={'course_codes': [mandatory_code, replacement_code]},
        )
        assert student_b_plan.status_code == 201, student_b_plan.text
        student_b_plan_id = student_b_plan.json()['id']

        revision = client.patch(
            f'/api/dosen/rencana-studi/{student_b_plan_id}',
            headers=advisor_headers,
            json={'status': 'revision_requested', 'advisor_note': 'Perbarui pilihan mata kuliah.', 'rejected_course_codes': [replacement_code]},
        )
        assert revision.status_code == 200
        second_request = client.post(
            '/api/mahasiswa/kprs',
            headers=student_a_headers,
            json={
                'study_plan_id': plan_id,
                'course_codes': [mandatory_code, replacement_code],
                'reason': 'Perubahan jadwal kuliah',
            },
        )
        assert second_request.status_code == 201, second_request.text
        approved = client.put(
            f"/api/dosen/kprs/{second_request.json()['id']}",
            headers=advisor_headers,
            json={'status': 'approved', 'note': 'Validasi akademik lolos.'},
        )
        assert approved.status_code == 200, approved.text

        db = SessionLocal()
        updated_plan = db.query(StudyPlan).filter(StudyPlan.id == plan_id).one()
        updated_request = db.query(KprsRequest).filter(
            KprsRequest.id == second_request.json()['id'],
        ).one()
        assert updated_plan.status == 'approved'
        updated_codes = {item['code'] for item in json.loads(updated_plan.courses_json)}
        assert updated_codes == {mandatory_code, replacement_code}
        assert updated_request.status == 'approved'
        review_audit = db.query(AuditLog).filter(
            AuditLog.actor_id == advisor_id,
            AuditLog.action == 'kprs_review',
            AuditLog.entity_id == str(updated_request.id),
        ).one()
        assert '"approved"' in review_audit.new_value
        db.close()
    finally:
        db = SessionLocal()
        student_ids = [student_a_id, student_b_id]
        plan_ids = [
            item[0] for item in db.query(StudyPlan.id).filter(
                StudyPlan.student_id.in_(student_ids),
            ).all()
        ]
        db.query(KprsRequest).filter(
            KprsRequest.study_plan_id.in_(plan_ids),
        ).delete(synchronize_session=False)
        db.query(AdvisorCourseFeedback).filter(
            AdvisorCourseFeedback.study_plan_id.in_(plan_ids),
        ).delete(synchronize_session=False)
        db.query(StudyPlan).filter(StudyPlan.id.in_(plan_ids)).delete(synchronize_session=False)
        db.query(KhsDocument).filter(KhsDocument.student_id.in_(student_ids)).delete(synchronize_session=False)
        db.query(StudentRecord).filter(StudentRecord.student_id.in_(student_ids)).delete(synchronize_session=False)
        db.query(AuditLog).filter(
            AuditLog.actor_id.in_([*student_ids, advisor_id]),
        ).delete(synchronize_session=False)
        db.query(SystemSetting).filter(SystemSetting.key.in_([
            'kprs_period_start',
            'kprs_period_end',
        ])).delete(synchronize_session=False)
        db.query(Course).filter(Course.code.in_([original_code, replacement_code, mandatory_code])).delete(synchronize_session=False)
        db.query(User).filter(User.id.in_([*student_ids, advisor_id])).delete(synchronize_session=False)
        db.commit()
        db.close()
