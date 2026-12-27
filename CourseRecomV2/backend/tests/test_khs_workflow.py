import hashlib
from uuid import uuid4

from fastapi.testclient import TestClient

from app.database import SessionLocal, ensure_schema
from app.deps import create_access_token, get_password_hash
from app.main import app
from app.models import AuditLog, Course, KhsDocument, StudentRecord, StudyPlan, User
from app.services.recommendation import _interest_matches, _similarity
from app.services.time_utils import utc_now_naive


def test_uploaded_khs_pdfs_download_byte_identically(monkeypatch):
    ensure_schema()
    nim = 'PDF' + uuid4().hex[:9].upper()
    pdf_documents = [
        b'%PDF-1.4\nsynthetic one\n%%EOF\n',
        b'%PDF-1.7\nsynthetic two with more bytes\n%%EOF\n',
        b'%PDF-2.0\nsynthetic three\n%%EOF\n',
    ]
    db = SessionLocal()
    student = User(nim=nim, full_name='Uji PDF Sintetis', password_hash='unused', role='mahasiswa')
    db.add(student)
    db.commit()
    student_id = student.id
    db.close()

    monkeypatch.setattr(
        'app.api.routes.mahasiswa.parse_khs_pdf',
        lambda _content: {
            'metadata': {'nim': nim, 'full_name': 'Uji PDF Sintetis', 'program_study': 'STI',
                         'current_semester': 1, 'ipk': 3.5},
            'semesters': [], 'warnings': [], 'source_type': 'pdf',
        },
    )
    try:
        with TestClient(app) as client:
            headers = {'Authorization': 'Bearer ' + create_access_token(nim, 'mahasiswa')}
            for index, source_bytes in enumerate(pdf_documents, start=1):
                upload = client.post(
                    '/api/mahasiswa/khs/preview',
                    headers=headers,
                    files={'file': (f'sintetis-{index}.pdf', source_bytes, 'application/pdf')},
                )
                assert upload.status_code == 200, upload.text
                document_id = upload.json()['id']
                stored = SessionLocal()
                document = stored.query(KhsDocument).filter_by(id=document_id).one()
                assert document.content == source_bytes
                assert document.sha256 == hashlib.sha256(source_bytes).hexdigest()
                stored.close()

                downloaded = client.get(f'/api/mahasiswa/khs/{document_id}/file', headers=headers)
                assert downloaded.status_code == 200
                assert downloaded.headers['content-type'].startswith('application/pdf')
                assert downloaded.headers['content-disposition'].startswith('attachment;')
                assert len(downloaded.content) == len(source_bytes)
                assert downloaded.content == source_bytes
                assert hashlib.sha256(downloaded.content).hexdigest() == hashlib.sha256(source_bytes).hexdigest()

            # Historical single-PDF records used an eight-byte length prefix.
            legacy_bytes = b'%PDF-1.4\nlegacy synthetic\n%%EOF\n'
            legacy = KhsDocument(
                student_id=student_id, filename='legacy.pdf', sha256='0' * 64, status='pending',
                parsed_data='{}', content=len(legacy_bytes).to_bytes(8, 'big') + legacy_bytes,
                created_at=utc_now_naive(),
            )
            db = SessionLocal()
            db.add(legacy)
            db.commit()
            legacy_id = legacy.id
            db.close()
            legacy_download = client.get(f'/api/mahasiswa/khs/{legacy_id}/file', headers=headers)
            assert legacy_download.status_code == 200
            assert legacy_download.content == legacy_bytes
    finally:
        db = SessionLocal()
        db.query(KhsDocument).filter(KhsDocument.student_id == student_id).delete()
        db.query(AuditLog).filter(AuditLog.actor_id == student_id).delete(synchronize_session=False)
        db.query(User).filter(User.id == student_id).delete()
        db.commit()
        db.close()


def test_two_student_interests_match_course_catalog_specializations():
    assert _interest_matches('Peminatan Manajemen SI', 'Manajemen Sistem Informasi')
    assert _interest_matches('Kecerdasan Bisnis (KB)', 'Data Analytics')
    assert not _interest_matches('Kecerdasan Bisnis (KB)', 'Data Scientist')
    assert _interest_matches('Manajemen & Sistem Informasi', 'Manajemen Sistem Informasi')
    assert _interest_matches('Peminatan Kecerdasan Bisnis', 'Kecerdasan Bisnis')
    assert _interest_matches('Data Analytics', 'Kecerdasan Bisnis')
    assert not _interest_matches('Data', 'Kecerdasan Bisnis')
    assert not _interest_matches('Peminatan Kecerdasan Bisnis', 'Manajemen Sistem Informasi')
    assert not _interest_matches('Peminatan Manajemen SI', 'Kecerdasan Bisnis')


def test_student_similarity_matches_course_names_when_codes_differ():
    student_records = [
        StudentRecord(course_code='TI101', course_name='Algoritma Dasar', grade='A'),
        StudentRecord(course_code='TI201', course_name='Basis Data', grade='B'),
    ]
    peer_records = [
        StudentRecord(course_code='03045018', course_name='Algoritma-Dasar', grade='A'),
        StudentRecord(course_code='03045022', course_name='Basis Data', grade='B'),
    ]

    assert _similarity(student_records, peer_records) == 1.0


def test_khs_preview_is_not_saved_until_confirmation_and_rules_filter_courses(monkeypatch):
    ensure_schema()
    nim = 'TESTKHS9001'
    db = SessionLocal()
    db.query(Course).filter(Course.code.in_([
        'TST301', 'TST302', 'TST305', 'TST306', 'TST310', 'TST309',
        'TST308', 'TST303', 'TST304',
    ])).delete(synchronize_session=False)
    db.query(User).filter(User.nim.in_([nim, 'TESTPEER9001'])).delete(synchronize_session=False)
    db.commit()
    student = User(
        nim=nim,
        full_name='Mahasiswa Uji',
        role='mahasiswa',
        password_hash=get_password_hash('test-password'),
        ipk=3.4,
        kuota_sks=22,
        interests='Software Engineer',
    )
    advisor = db.query(User).filter(User.nim == 'pa001', User.role == 'dosen').first()
    if advisor:
        student.advisor_id = advisor.id
    peer = User(
        nim='TESTPEER9001',
        full_name='Mahasiswa Pembanding',
        role='mahasiswa',
        program_study='Teknik Informatika',
        password_hash=get_password_hash('test-password'),
    )
    eligible = Course(
        code='TST301', name='Kursus Layak', sks=3, semester=5, category='Matkul Pengayaan Software Engineer',
        prerequisite_codes='PRE001',
    )
    missing_prereq = Course(
        code='TST302', name='Kursus Prasyarat', sks=3, semester=5, category='Matkul Pengayaan',
        prerequisite_codes='MISSING',
    )
    d_grade_prereq = Course(
        code='TST305', name='Prasyarat Nilai D', sks=3, semester=5, category='Matkul Pengayaan',
        prerequisite_codes='PRE002',
    )
    failed_grade_prereq = Course(
        code='TST306', name='Prasyarat Nilai E', sks=3, semester=5, category='Matkul Pengayaan',
        prerequisite_codes='PRE003',
    )
    jaringan_course = Course(
        code='TST310', name='Jaringan Komputer dan Komunikasi Data', sks=3,
        semester=5, category='Jaringan',
    )
    jaringan_prereq_course = Course(
        code='TST309', name='Kursus dengan Prasyarat Jaringan', sks=3, semester=5,
        category='Matkul Pengayaan Jaringan', prerequisite_codes='PRE001',
    )
    failed_repeat_course = Course(
        code='TST308', name='Kursus yang Harus Diulang', sks=3, semester=5, category='Matkul Pengayaan',
    )
    previously_passed = Course(
        code='TST303', name='Kursus Pernah Lulus', sks=3, semester=5, category='Matkul Pengayaan',
        prerequisite_codes='',
    )
    multi_semester_course = Course(
        code='TST304', name='Kursus Multi Semester', sks=2, semester=5,
        available_semesters='3,5', category='Matkul Pengayaan', description='Catatan dari katalog.',
        prerequisite_text='PRE001 wajib lulus', prerequisite_codes='PRE001',
    )
    db.add_all([
        student, eligible, missing_prereq, d_grade_prereq, failed_grade_prereq,
        jaringan_course, jaringan_prereq_course, failed_repeat_course,
        previously_passed, multi_semester_course,
    ])
    db.add(peer)
    db.commit()
    student_id = student.id
    peer_id = peer.id
    db.add_all([
        StudentRecord(
            student_id=peer_id,
            course_code='PEER-PRE',
            course_name='Prasyarat',
            semester=1,
            grade='A',
        ),
        StudentRecord(
            student_id=peer_id,
            course_code='PEER301',
            course_name='Kursus Layak',
            semester=5,
            grade='A',
        ),
    ])
    db.commit()
    db.close()

    def parsed_khs(_content):
        return {
            'metadata': {
                'nim': nim,
                'full_name': 'Mahasiswa Uji',
                'program_study': 'Teknik Informatika',
                'current_semester': 4,
                'ipk': 3.4,
            },
            'semesters': [
                {
                    'semester': 1,
                    'ip_semester': 3.5,
                    'courses': [
                        {'semester': 1, 'code': 'PRE001', 'name': 'Prasyarat', 'sks': 3, 'grade': 'A', 'numeric_grade': 90, 'grade_point': 4},
                        {'semester': 1, 'code': 'TST303', 'name': 'Kursus Pernah Lulus', 'sks': 3, 'grade': 'B', 'numeric_grade': 80, 'grade_point': 3},
                        {'semester': 1, 'code': 'PRE002', 'name': 'Prasyarat Nilai D', 'sks': 3, 'grade': 'D', 'numeric_grade': 60, 'grade_point': 1},
                        {'semester': 1, 'code': 'PRE003', 'name': 'Prasyarat Nilai E', 'sks': 3, 'grade': 'E', 'numeric_grade': 40, 'grade_point': 0},
                        {'semester': 1, 'code': '090450026', 'name': 'Jaringan Komp. & Kom.Data', 'sks': 3, 'grade': 'A', 'numeric_grade': 90, 'grade_point': 4},
                        {'semester': 1, 'code': 'TST308', 'name': 'Kursus yang Harus Diulang', 'sks': 3, 'grade': 'E', 'numeric_grade': 40, 'grade_point': 0},
                        {'semester': 1, 'code': 'OTHER0', 'name': 'Kursus Lain', 'sks': 3, 'grade': 'C', 'numeric_grade': 70, 'grade_point': 2},
                    ],
                },
                {
                    'semester': 2,
                    'ip_semester': 3.4,
                    'courses': [
                        {'semester': 2, 'code': 'OTHER1', 'name': 'Kursus Lain', 'sks': 3, 'grade': 'B', 'numeric_grade': 80, 'grade_point': 3},
                    ],
                },
            ],
            'warnings': [],
        }

    monkeypatch.setattr('app.api.routes.mahasiswa.parse_khs_pdf', parsed_khs)
    try:
        with TestClient(app) as client:
            login = client.post('/api/auth/login', json={'username': nim, 'password': 'test-password'})
            assert login.status_code == 200
            headers = {'Authorization': f"Bearer {login.json()['access_token']}"}

            preview = client.post(
                '/api/mahasiswa/khs/preview',
                headers=headers,
                files={'file': ('riwayat.pdf', b'%PDF-test', 'application/pdf')},
            )
            assert preview.status_code == 200, preview.text
            preview_data = preview.json()
            assert preview_data['status'] == 'pending'

            db = SessionLocal()
            assert db.query(StudentRecord).filter(StudentRecord.student_id == student_id).count() == 0
            db.close()

            confirmation_url = f"/api/mahasiswa/khs/{preview_data['id']}/confirm"
            confirmation_payload = {
                'nim': nim,
                'full_name': 'Mahasiswa Uji',
                'program_study': 'Teknik Informatika',
                'current_semester': 4,
                'ipk': 4.0,
                'ip_semesters': {'1': 3.5},
                'courses': [
                    course
                    for semester in preview_data['semesters']
                    for course in semester['courses']
                ],
            }
            missing_ips = client.post(
                confirmation_url,
                headers=headers,
                json=confirmation_payload,
            )
            assert missing_ips.status_code == 422
            assert 'IPS wajib diisi' in missing_ips.text

            confirmation_payload['ip_semesters'] = {'1': 3.5, '2': 3.4, '3': 3.5, '4': 3.2}
            confirmation = client.post(
                confirmation_url,
                headers=headers,
                json=confirmation_payload,
            )
            assert confirmation.status_code == 200
            assert confirmation.json()['status'] == 'confirmed'
            db = SessionLocal()
            khs_audit = db.query(AuditLog).filter(
                AuditLog.actor_id == student_id,
                AuditLog.action == 'khs_confirmed',
                AuditLog.entity_id == str(preview_data['id']),
            ).one()
            assert 'confirmed' in khs_audit.new_value
            assert 'course_count' in khs_audit.new_value
            saved_duplicate_records = (
                db.query(StudentRecord)
                .filter(
                    StudentRecord.student_id == student_id,
                    StudentRecord.course_name == 'Kursus Lain',
                )
                .all()
            )
            assert len(saved_duplicate_records) == 2
            assert {record.semester for record in saved_duplicate_records} == {1, 2}
            grades_by_semester = {
                record.semester: record.grade
                for record in saved_duplicate_records
            }
            assert grades_by_semester == {1: 'C', 2: 'B'}
            db.close()

            profile_after_confirmation = client.get('/api/mahasiswa/profil', headers=headers)
            assert profile_after_confirmation.status_code == 200
            assert profile_after_confirmation.json()['ipk'] == 3.4

            result = client.get('/api/mahasiswa/rekomendasi', headers=headers)
            assert result.status_code == 200
            recommendation_data = result.json()
            assert recommendation_data['target_semester'] == 5
            assert recommendation_data['profile']['kuota_sks'] == 24
            recommended_codes = {item['code'] for item in recommendation_data['recommendations']}
            rejected_codes = {item['code'] for item in recommendation_data['rejected']}
            assert 'TST301' in recommended_codes
            similar_course = next(
                item for item in recommendation_data['recommendations']
                if item['code'] == 'TST301'
            )
            assert similar_course['factors']['similar_students'] > 0
            assert similar_course['factors']['interest'] > 0
            assert similar_course['factors']['course_pattern'] > 0
            assert 'TST304' in recommended_codes
            assert 'TST305' in recommended_codes
            assert 'TST309' in recommended_codes
            assert 'TST302' in rejected_codes
            assert 'TST306' in rejected_codes
            assert 'TST303' in rejected_codes
            assert 'TST308' in rejected_codes
            profile = client.get('/api/mahasiswa/profil', headers=headers)
            assert profile.status_code == 200
            assert profile.json()['kuota_sks'] == 24
            multi_semester_recommendation = next(
                item for item in recommendation_data['recommendations'] if item['code'] == 'TST304'
            )
            assert multi_semester_recommendation['description'] == 'Catatan dari katalog.'
            assert multi_semester_recommendation['prerequisite_text'] == 'PRE001 wajib lulus'
            assert multi_semester_recommendation['semester'] == 5
            assert next(
                item for item in recommendation_data['recommendations'] if item['code'] == 'TST301'
            )['factors']['interest'] == 100
            assert next(
                item for item in recommendation_data['recommendations'] if item['code'] == 'TST309'
            )['factors']['interest'] == 0
            saved_draft = client.put(
                '/api/mahasiswa/rencana-studi/draft',
                headers=headers,
                json={'course_codes': ['TST301']},
            )
            assert saved_draft.status_code == 200, saved_draft.text
            assert saved_draft.json()['status'] == 'draft'
            persisted_drafts = client.get('/api/mahasiswa/rencana-studi', headers=headers)
            assert any(plan['id'] == saved_draft.json()['id'] for plan in persisted_drafts.json())
            removed_draft = client.delete(f"/api/mahasiswa/rencana-studi/{saved_draft.json()['id']}", headers=headers)
            assert removed_draft.status_code == 204
            antara_courses = {
                item['code']: item for item in recommendation_data['semester_antara']
            }
            assert set(antara_courses) == {'PRE003', 'TST308'}
            assert antara_courses['TST308']['grade'] == 'E'
            assert antara_courses['PRE003']['grade'] == 'E'
            assert 'MISSING' in recommendation_data['rejected'][0]['reason_block'] or any(
                'MISSING' in item['reason_block'] for item in recommendation_data['rejected']
            )
            with monkeypatch.context() as quota_patch:
                mocked_recommendations = lambda *_: {
                    'status': 'ready',
                    'message': None,
                    'target_semester': 3,
                    'recommendations': [
                        {'code': f'CAP00{number}', 'sks': 9}
                        for number in range(1, 4)
                    ],
                    'rejected': [],
                    'profile': {'kuota_sks': 24},
                }
                quota_patch.setattr(
                    'app.api.routes.mahasiswa.build_recommendation_result',
                    mocked_recommendations,
                )
                quota_patch.setattr(
                    'app.services.academic.build_recommendation_result',
                    mocked_recommendations,
                )
                over_quota_submission = client.post(
                    '/api/mahasiswa/rencana-studi',
                    headers=headers,
                    json={'course_codes': ['CAP001', 'CAP002', 'CAP003']},
                )
                assert over_quota_submission.status_code == 422
                assert over_quota_submission.json()['detail'] == (
                    'Total SKS melebihi batas maksimum (24 SKS).'
                )
            invalid_submission = client.post(
                '/api/mahasiswa/rencana-studi',
                headers=headers,
                json={'course_codes': ['TST302']},
            )
            assert invalid_submission.status_code == 422
            submission = client.post(
                '/api/mahasiswa/rencana-studi',
                headers=headers,
                json={'course_codes': ['TST301']},
            )
            assert submission.status_code == 201, submission.text
            submitted_plan = submission.json()
            assert submitted_plan['semester'] == 5
            assert submitted_plan['status'] == 'pending'
            assert submitted_plan['courses'][0]['code'] == 'TST301'
            db = SessionLocal()
            plan_audit = db.query(AuditLog).filter(
                AuditLog.actor_id == student_id,
                AuditLog.action == 'study_plan_submitted',
                AuditLog.entity_id == str(submitted_plan['id']),
            ).one()
            assert 'TST301' in plan_audit.new_value
            db.close()
            own_plans = client.get('/api/mahasiswa/rencana-studi', headers=headers)
            assert own_plans.status_code == 200
            assert own_plans.json()[0]['id'] == submitted_plan['id']
            duplicate_submission = client.post(
                '/api/mahasiswa/rencana-studi',
                headers=headers,
                json={'course_codes': ['TST301']},
            )
            assert duplicate_submission.status_code == 409
            db = SessionLocal()
            plan = db.query(StudyPlan).filter(StudyPlan.id == submitted_plan['id']).one()
            plan.status = 'approved'
            db.commit()
            db.close()
            locked_submission = client.post(
                '/api/mahasiswa/rencana-studi',
                headers=headers,
                json={'course_codes': ['TST301']},
            )
            assert locked_submission.status_code == 409
            assert locked_submission.json()['detail'] == (
                'KRS sudah disetujui dan tidak dapat diubah.'
            )
    finally:
        db = SessionLocal()
        db.query(StudentRecord).filter(StudentRecord.student_id == student_id).delete()
        db.query(KhsDocument).filter(KhsDocument.student_id == student_id).delete()
        db.query(StudyPlan).filter(StudyPlan.student_id == student_id).delete()
        db.query(StudentRecord).filter(StudentRecord.student_id == peer_id).delete()
        db.query(Course).filter(Course.code.in_([
            'TST301', 'TST302', 'TST303', 'TST304', 'TST305', 'TST306',
            'TST308', 'TST309', '09045026',
        ])).delete(synchronize_session=False)
        db.query(AuditLog).filter(AuditLog.actor_id.in_([student_id, peer_id])).delete(
            synchronize_session=False,
        )
        db.query(User).filter(User.id == student_id).delete()
        db.query(User).filter(User.id == peer_id).delete()
        db.commit()
        db.close()


def test_multiple_khs_images_create_a_reviewable_preview(monkeypatch):
    ensure_schema()
    nim = 'TESTIMG9001'
    db = SessionLocal()
    student = User(
        nim=nim,
        full_name='Mahasiswa Foto',
        role='mahasiswa',
        password_hash=get_password_hash('test-password'),
    )
    db.add(student)
    db.commit()
    student_id = student.id
    db.close()

    def parsed_images(contents):
        assert contents == [b'page-one', b'page-two']
        return {
            'metadata': {
                'nim': nim,
                'full_name': 'Mahasiswa Foto',
                'program_study': 'Teknik Informatika',
                'current_semester': 1,
                'ipk': 3.5,
            },
            'semesters': [{
                'semester': 1,
                'ip_semester': 3.5,
                'courses': [{
                    'semester': 1,
                    'code': 'TI101',
                    'name': 'Algoritma Dasar',
                    'sks': 3,
                    'grade': 'A',
                    'numeric_grade': 90,
                    'grade_point': 4,
                }],
            }],
            'warnings': [],
            'source_type': 'image',
        }

    monkeypatch.setattr('app.api.routes.mahasiswa.parse_khs_images', parsed_images)
    try:
            with TestClient(app) as client:
                login = client.post('/api/auth/login', json={'username': nim, 'password': 'test-password'})
                assert login.status_code == 200
                headers = {'Authorization': f"Bearer {login.json()['access_token']}"}

                response = client.post(
                    '/api/mahasiswa/khs/preview',
                    headers=headers,
                    files=[
                        ('files', ('halaman-1.jpg', b'page-one', 'image/jpeg')),
                        ('files', ('halaman-2.jpg', b'page-two', 'image/jpeg')),
                    ],
                )

                assert response.status_code == 200, response.text
                preview = response.json()
                assert preview['status'] == 'pending'
                assert preview['source_type'] == 'image'
                assert preview['filename'] == 'halaman-1.jpg, halaman-2.jpg'
                db = SessionLocal()
                assert db.query(StudentRecord).filter(StudentRecord.student_id == student_id).count() == 0
                preview_audit = db.query(AuditLog).filter(
                    AuditLog.actor_id == student_id,
                    AuditLog.action == 'khs_preview_uploaded',
                    AuditLog.entity_id == str(preview['id']),
                ).one()
                assert 'sha256' in preview_audit.new_value
                assert 'file_count' in preview_audit.new_value
                db.close()

                discarded = client.delete(
                    f"/api/mahasiswa/khs/{preview['id']}",
                    headers=headers,
                )
                assert discarded.status_code == 200
                assert discarded.json()['status'] == 'discarded'
                db = SessionLocal()
                discard_audit = db.query(AuditLog).filter(
                    AuditLog.actor_id == student_id,
                    AuditLog.action == 'khs_preview_discarded',
                    AuditLog.entity_id == str(preview['id']),
                ).one()
                assert 'pending' in discard_audit.old_value
                db.close()
    finally:
            db = SessionLocal()
            db.query(KhsDocument).filter(KhsDocument.student_id == student_id).delete()
            db.query(AuditLog).filter(AuditLog.actor_id == student_id).delete(
                synchronize_session=False,
            )
            db.query(User).filter(User.id == student_id).delete()
            db.commit()
            db.close()
