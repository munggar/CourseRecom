import hashlib
import json
from io import BytesIO
from pypdf import PdfReader
from datetime import datetime, timezone
from uuid import uuid4

from fastapi.testclient import TestClient

from app.config import settings
from app.database import SessionLocal
from app.deps import create_access_token, get_password_hash
from app.main import app
from app.models import OfficialKrsDocument, StudyPlan, User
from app.services.official_krs import (
    build_official_krs_pdf,
    build_verification_url,
    create_verification_token,
    verify_token,
)


def test_official_krs_pdf_has_hmac_verified_qr_token():
    canonical_hash = hashlib.sha256(b'approved krs payload').hexdigest()
    token = create_verification_token(15, 3, canonical_hash)
    verified = verify_token(token)

    content, content_hash = build_official_krs_pdf(
        '2203001',
        'Mahasiswa Uji',
        15,
        5,
        [{
            'code': 'IF101',
            'name': 'Pengujian Sistem',
            'sks': 3,
            'class_name': '5A',
            'day': 'Senin',
            'start_time': '08:00',
            'end_time': '10:30',
            'room': 'FT301',
            'campus': 'Ps-Rebo FT',
            'lecturer_name': 'Dosen Contoh, M.Kom.',
        }],
        'http://localhost/api/krs/verify/' + token,
        program_study='Sistem dan Teknologi Informasi',
        faculty_name='Fakultas Teknologi Industri dan Informatika',
        academic_term='Semester Ganjil 2026/2027 (Semester ke-5)',
        advisor_name='Dosen Pembimbing',
        advisor_nim='NIP001',
        issue_date='Jakarta, 18 November 2026',
    )

    assert verified['plan'] == 15
    assert verified['student'] == 3
    assert verified['sha256'] == canonical_hash
    assert verify_token(token + 'tampered') is None
    assert content.startswith(b'%PDF')
    assert hashlib.sha256(content).hexdigest() == content_hash
    pdf_text = ' '.join(' '.join(page.extract_text() or '' for page in PdfReader(BytesIO(content)).pages).split())
    for label in (
        'UNIVERSITAS MUHAMMADIYAH PROF. DR. HAMKA',
        'KRS MAHASISWA',
        'Fakultas Teknologi Industri dan Informatika',
        'Sistem dan Teknologi Informasi',
        'Mata Kuliah',
        'Jadwal Kuliah',
        'Kampus',
        'Ps-Rebo FT',
        'Pengajar',
        'Pengujian Sistem',
        'Dosen Pembimbing',
        'Jumlah Mata Kuliah',
        'Jumlah SKS Mata Kuliah',
    ):
        assert label in pdf_text


def test_verification_url_uses_configured_public_api_and_rejects_internal_hosts(monkeypatch):
    monkeypatch.setattr(settings, 'environment', 'testing')
    monkeypatch.setattr(settings, 'public_api_base_url', 'https://api.example.edu/api')
    assert build_verification_url('http://backend:8000/', 'signed-token') == (
        'https://api.example.edu/api/krs/verify/signed-token'
    )

    monkeypatch.setattr(settings, 'public_api_base_url', 'http://backend:8000/api')
    try:
        build_verification_url('http://localhost:8000/', 'signed-token')
    except ValueError as exc:
        assert 'internal' in str(exc)
    else:
        raise AssertionError('Internal Docker hostnames must not be used in QR URLs.')


def test_verification_url_does_not_fallback_to_localhost_in_production(monkeypatch):
    monkeypatch.setattr(settings, 'environment', 'production')
    monkeypatch.setattr(settings, 'public_api_base_url', '')

    try:
        build_verification_url('http://localhost:8000/', 'signed-token')
    except ValueError as exc:
        assert 'production' in str(exc)
    else:
        raise AssertionError('Production must not derive a localhost QR URL.')


def test_old_official_krs_is_rejected_after_plan_changes():
    suffix = uuid4().hex[:8].upper()
    student_nim = 'QR' + suffix
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    db = SessionLocal()
    student = User(
        nim=student_nim,
        full_name='Mahasiswa Verifikasi',
        role='mahasiswa',
        password_hash=get_password_hash('student-password'),
    )
    db.add(student)
    db.flush()
    courses = [{'code': 'QR101', 'name': 'Mata Kuliah QR', 'sks': 3}]
    plan = StudyPlan(
        student_id=student.id,
        semester=3,
        courses_json=json.dumps(courses),
        status='approved',
        advisor_note='',
        created_at=now,
        updated_at=now,
    )
    db.add(plan)
    db.flush()
    canonical = json.dumps({
        'format_version': 3,
        'plan_id': plan.id,
        'student_id': student.id,
        'status': plan.status,
        'semester': plan.semester,
        'courses': courses,
    }, sort_keys=True, separators=(',', ':'))
    canonical_hash = hashlib.sha256(canonical.encode()).hexdigest()
    token = create_verification_token(plan.id, student.id, canonical_hash)
    content, content_hash = build_official_krs_pdf(
        student.nim,
        student.full_name,
        plan.id,
        plan.semester,
        courses,
        f'https://api.example.edu/api/krs/verify/{token}',
    )
    db.add(OfficialKrsDocument(
        study_plan_id=plan.id,
        student_id=student.id,
        sha256=content_hash,
        verification_token=token,
        content=content,
        issued_at=now,
    ))
    plan_id = plan.id
    student_id = student.id
    db.commit()

    client = TestClient(app)
    session_token = create_access_token(student.nim, student.role, student.token_version or 0)
    official_pdf_response = client.get(
        f'/api/mahasiswa/rencana-studi/{plan_id}/pdf-resmi?inline=true',
        headers={'Authorization': f'Bearer {session_token}'},
    )
    assert official_pdf_response.status_code == 200
    assert official_pdf_response.headers['content-type'].startswith('application/pdf')
    assert official_pdf_response.headers['content-disposition'].startswith('inline;')
    assert official_pdf_response.headers['content-security-policy'] == (
        "default-src 'none'; frame-ancestors 'self'"
    )
    assert official_pdf_response.headers['x-frame-options'] == 'SAMEORIGIN'
    assert official_pdf_response.content.startswith(b'%PDF-')

    browser_page = client.get(
        f'/api/krs/verify/{token}',
        headers={'Accept': 'text/html'},
    )
    assert browser_page.status_code == 200
    assert browser_page.headers['content-type'].startswith('text/html')
    assert 'Dokumen KRS terverifikasi' in browser_page.text
    assert 'DOKUMEN VALID' in browser_page.text
    assert 'Salin kode verifikasi' in browser_page.text
    assert 'documentHash' in browser_page.text

    api_response = client.get(f'/api/krs/verify/{token}')
    assert api_response.status_code == 200
    assert api_response.json()['valid'] is True

    plan.courses_json = json.dumps([
        {'code': 'QR102', 'name': 'Mata Kuliah Pengganti', 'sks': 3},
    ])
    db.commit()
    db.close()

    client = TestClient(app)
    try:
        verification = client.get(f'/api/krs/verify/{token}')
        assert verification.status_code == 404
        invalid_browser = client.get(
            f'/api/krs/verify/{token}',
            headers={'Accept': 'text/html'},
        )
        assert invalid_browser.status_code == 404
        assert invalid_browser.headers['content-type'].startswith('text/html')
        assert 'Dokumen KRS tidak valid' in invalid_browser.text
        document_verification = client.post(
            f'/api/krs/verify/{token}/document',
            files={'document': ('KRS.pdf', content, 'application/pdf')},
        )
        assert document_verification.status_code == 404
    finally:
        db = SessionLocal()
        db.query(OfficialKrsDocument).filter(
            OfficialKrsDocument.study_plan_id == plan_id,
        ).delete(synchronize_session=False)
        db.query(StudyPlan).filter(StudyPlan.id == plan_id).delete(synchronize_session=False)
        db.query(User).filter(User.id == student_id).delete(synchronize_session=False)
        db.commit()
        db.close()
