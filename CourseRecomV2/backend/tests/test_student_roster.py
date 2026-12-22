import csv
from io import BytesIO, StringIO
from datetime import datetime, timezone
from uuid import uuid4

from fastapi.testclient import TestClient
from openpyxl import Workbook

from app.database import SessionLocal
from app.config import settings
from app.deps import create_access_token, get_password_hash
from app.main import app
from app.models import AuditLog, StudentRosterEntry, User
from app.services.login_rate_limit import reset_login_rate_limit_state


def _login_admin(client: TestClient) -> dict[str, str]:
    reset_login_rate_limit_state()
    login = client.post(
        '/api/auth/login',
        json={'username': 'admin', 'password': 'password123', 'role': 'admin'},
    )
    assert login.status_code == 200, login.text
    return {'Authorization': f"Bearer {login.json()['access_token']}"}


def _roster_csv(rows: list[list[str]]) -> bytes:
    output = StringIO(newline='')
    writer = csv.writer(output)
    writer.writerow(['NIM', 'Nama Lengkap', 'Program Studi', 'Angkatan'])
    writer.writerows(rows)
    return output.getvalue().encode('utf-8')


def _cleanup(nims: list[str], admin_id: int | None) -> None:
    reset_login_rate_limit_state()
    db = SessionLocal()
    try:
        db.query(StudentRosterEntry).filter(StudentRosterEntry.nim.in_(nims)).delete(synchronize_session=False)
        student_ids = [
            row[0] for row in db.query(User.id).filter(User.nim.in_(nims)).all()
        ]
        if student_ids:
            db.query(AuditLog).filter(AuditLog.actor_id.in_(student_ids)).delete(synchronize_session=False)
            db.query(User).filter(User.id.in_(student_ids)).delete(synchronize_session=False)
        if admin_id is not None:
            db.query(AuditLog).filter(
                AuditLog.actor_id == admin_id,
                AuditLog.entity_type == 'student_roster',
                AuditLog.entity_id == 'batch',
            ).delete(synchronize_session=False)
        db.commit()
    finally:
        db.close()


def test_admin_import_creates_student_account():
    nim = f'ROSTER{uuid4().hex[:10]}'
    client = TestClient(app)
    admin_id = None
    try:
        headers = _login_admin(client)
        db = SessionLocal()
        admin_id = db.query(User.id).filter(User.nim == 'admin').scalar()
        db.close()

        imported = client.post(
            '/api/admin/student-roster/import',
            headers=headers,
            files={
                'file': (
                    'roster.csv',
                    _roster_csv([[nim, 'Mahasiswa Roster Uji', 'Sistem dan Teknologi Informasi', '2022']]),
                    'text/csv',
                )
            },
        )
        assert imported.status_code == 200, imported.text
        result = imported.json()
        assert result['imported'] == 1
        assert result['created_accounts'] == 1
        assert result['already_registered'] == 0
        assert result['registered'] >= 1
        assert result['waiting'] == 0
        assert len(result['credentials']) == 1

        credential = result['credentials'][0]
        assert credential['nim'] == nim
        assert credential['username'] == nim
        assert credential['temporary_password'] == settings.student_default_password

        student_login = client.post(
            '/api/auth/login',
            json={
                'username': credential['username'],
                'password': credential['temporary_password'],
                'role': 'mahasiswa',
            },
        )
        assert student_login.status_code == 200, student_login.text
        assert student_login.json()['password_change_recommended'] is True
        takeover = client.post('/api/auth/register', json={
            'nim': nim,
            'full_name': 'Mahasiswa Roster Uji',
            'program_study': 'STI',
            'interests': 'Kecerdasan Bisnis',
            'angkatan': '2022',
            'password': 'attacker-selected-password',
        })
        assert takeover.status_code == 410
        still_owned_by_roster = client.post(
            '/api/auth/login',
            json={'username': nim, 'password': credential['temporary_password']},
        )
        assert still_owned_by_roster.status_code == 200

        summary = client.get('/api/admin/student-roster', headers=headers)
        assert summary.status_code == 200
        assert summary.json()['registered'] >= 1
        assert summary.json()['waiting'] == 0

        db = SessionLocal()
        roster = db.query(StudentRosterEntry).filter(StudentRosterEntry.nim == nim).one()
        student = db.query(User).filter(User.nim == nim).one()
        assert roster.registered_user_id == student.id
        assert roster.registered_at is not None
        assert roster.registration_code_hash is None
        assert roster.registration_code_expires_at is None
        assert student.role == 'mahasiswa'
        assert student.password_hash != credential['temporary_password']
        db.close()

        repeated_import = client.post(
            '/api/admin/student-roster/import',
            headers=headers,
            files={
                'file': (
                    'roster.csv',
                    _roster_csv([[nim, 'Mahasiswa Roster Uji', 'Sistem dan Teknologi Informasi', '2022']]),
                    'text/csv',
                )
            },
        )
        assert repeated_import.status_code == 200, repeated_import.text
        assert repeated_import.json()['created_accounts'] == 0
        assert repeated_import.json()['already_registered'] == 1
        assert repeated_import.json()['credentials'] == []

        still_valid = client.post(
            '/api/auth/login',
            json={
                'username': credential['username'],
                'password': credential['temporary_password'],
                'role': 'mahasiswa',
            },
        )
        assert still_valid.status_code == 200, still_valid.text
        assert still_valid.json()['password_change_recommended'] is True

        retired_invitation_endpoint = client.post(
            '/api/admin/student-roster/invitations.csv',
            headers=headers,
        )
        assert retired_invitation_endpoint.status_code == 410
    finally:
        _cleanup([nim], admin_id)
        client.close()



def test_public_signup_cannot_create_account_outside_official_roster():
    nim = f'MANUAL{uuid4().hex[:10]}'
    client = TestClient(app)
    admin_id = None
    try:
        headers = _login_admin(client)
        db = SessionLocal()
        admin_id = db.query(User.id).filter(User.nim == 'admin').scalar()
        db.close()

        year = client.get('/api/auth/academic-year').json()['max_angkatan']
        signup = client.post('/api/auth/register', json={
            'nim': nim,
            'full_name': 'Mahasiswa Daftar Manual',
            'program_study': 'Sistem dan Teknologi Informasi',
            'interests': 'Manajemen Teknologi Informasi',
            'angkatan': str(year),
            'password': 'manual-student-password-123',
        })
        assert signup.status_code == 410, signup.text

        db = SessionLocal()
        assert db.query(StudentRosterEntry).filter(StudentRosterEntry.nim == nim).first() is None
        assert db.query(User).filter(User.nim == nim).first() is None
        db.close()
    finally:
        _cleanup([nim], admin_id)
        client.close()


def test_public_self_registration_endpoint_is_gone():
    client = TestClient(app)
    try:
        response = client.post('/api/auth/register', json={
            'nim': 'CONT000001',
            'full_name': 'Mahasiswa Lanjut Studi',
            'program_study': 'STI',
            'interests': 'Kecerdasan Bisnis',
            'angkatan': '2022',
            'password': 'continuing-student-password',
        })
        assert response.status_code == 410
        assert 'dinonaktifkan' in response.json()['detail'].lower()
    finally:
        client.close()


def test_roster_import_links_matching_legacy_account_without_changing_password():
    nim = f'LEGACY{uuid4().hex[:8]}'
    old_password = 'legacy-password-that-must-stop-working'
    old_password_hash = get_password_hash(old_password)
    client = TestClient(app)
    admin_id = None
    try:
        headers = _login_admin(client)
        db = SessionLocal()
        admin_id = db.query(User.id).filter(User.nim == 'admin').scalar()
        db.add(User(
            nim=nim,
            username=nim,
            full_name='Mahasiswa Legacy Resmi',
            program_study='Sistem dan Teknologi Informasi',
            angkatan='2022',
            role='mahasiswa',
            password_hash=old_password_hash,
        ))
        db.commit()
        db.close()

        year = client.get('/api/auth/academic-year').json()['max_angkatan']
        assert int(year) >= 2022
        imported = client.post(
            '/api/admin/student-roster/import',
            headers=headers,
            files={'file': ('legacy-roster.csv', _roster_csv([[nim, 'Mahasiswa Legacy Resmi', 'Sistem dan Teknologi Informasi', '2022']]), 'text/csv')},
        )
        assert imported.status_code == 200, imported.text
        result = imported.json()
        assert result['created_accounts'] == 0
        assert result['already_registered'] == 1
        assert result['credentials'] == []
        assert client.post('/api/auth/login', json={'username': nim, 'password': old_password}).status_code == 200
        db = SessionLocal()
        roster = db.query(StudentRosterEntry).filter(StudentRosterEntry.nim == nim).one()
        legacy = db.query(User).filter(User.nim == nim).one()
        assert roster.registered_user_id == legacy.id
        assert legacy.password_hash == old_password_hash
        db.close()
    finally:
        _cleanup([nim], admin_id)
        client.close()


def test_admin_roster_import_repairs_legacy_review_account_without_rotating_credentials(monkeypatch):
    nim = f'LEGACYREVIEW{uuid4().hex[:6]}'
    old_password = 'legacy-review-password-123'
    old_password_hash = get_password_hash(old_password)
    old_token_version = 4
    client = TestClient(app)
    admin_id = None
    try:
        headers = _login_admin(client)
        db = SessionLocal()
        admin_id = db.query(User.id).filter(User.nim == 'admin').scalar()
        legacy = User(
            nim=nim,
            username=nim,
            full_name='Mahasiswa Legacy Lama',
            program_study=None,
            angkatan='',
            role='mahasiswa',
            password_hash=old_password_hash,
            token_version=old_token_version,
        )
        db.add(legacy)
        db.flush()
        legacy_id = legacy.id
        db.add(StudentRosterEntry(
            nim=nim,
            full_name='Akun legacy perlu verifikasi',
            program_study='Belum diverifikasi',
            angkatan='0000',
            is_active=True,
            registration_mode='legacy_migration',
            student_type='legacy_existing',
            self_registration_eligible=False,
            academic_status='legacy_needs_review',
            registration_source='legacy_migration',
            registered_user_id=legacy.id,
            imported_at=datetime.now(timezone.utc).replace(tzinfo=None),
            registered_at=datetime.now(timezone.utc).replace(tzinfo=None),
        ))
        db.commit()
        db.close()

        monkeypatch.setattr(settings, 'environment', 'production')
        credentials = {'username': nim, 'password': old_password}
        assert client.post('/api/auth/login', json=credentials).status_code == 401
        old_token = create_access_token(nim, 'mahasiswa', old_token_version)
        assert client.get('/api/auth/me', headers={'Authorization': f'Bearer {old_token}'}).status_code == 401
        assert client.post('/api/auth/password/recover', json={
            'nim': nim, 'current_password': old_password, 'new_password': 'new-password-2026',
        }).status_code == 400

        imported = client.post(
            '/api/admin/student-roster/import',
            headers=headers,
            files={
                'file': (
                    'legacy-review.csv',
                    _roster_csv([[nim, 'Mahasiswa Sesuai Data Resmi', 'Sistem dan Teknologi Informasi', '2022']]),
                    'text/csv',
                )
            },
        )
        assert imported.status_code == 200, imported.text
        result = imported.json()
        assert result['created_accounts'] == 0
        assert result['already_registered'] == 1
        assert result['credentials'] == []

        db = SessionLocal()
        legacy = db.query(User).filter(User.id == legacy_id).one()
        roster = db.query(StudentRosterEntry).filter(StudentRosterEntry.nim == nim).one()
        assert legacy.full_name == 'Mahasiswa Sesuai Data Resmi'
        assert legacy.program_study == 'Sistem dan Teknologi Informasi'
        assert legacy.angkatan == '2022'
        assert legacy.password_hash == old_password_hash
        assert legacy.token_version == old_token_version
        assert roster.registered_user_id == legacy.id
        assert roster.academic_status == 'enrolled'
        assert roster.registration_source == 'admin_import'
        assert client.post(
            '/api/auth/login',
            json={'username': nim, 'password': old_password},
        ).status_code == 200
        db.close()
    finally:
        _cleanup([nim], admin_id)
        client.close()


def test_admin_password_reset_rotates_only_verified_roster_account():
    nim = f'RESET{uuid4().hex[:8]}'
    old_password = 'student-old-password-123'
    client = TestClient(app)
    admin_id = None
    student_id = None
    try:
        headers = _login_admin(client)
        db = SessionLocal()
        admin_id = db.query(User.id).filter(User.nim == 'admin').scalar()
        student = User(
            nim=nim,
            username=nim,
            full_name='Mahasiswa Reset Uji',
            program_study='Sistem dan Teknologi Informasi',
            angkatan='2022',
            role='mahasiswa',
            password_hash=get_password_hash(old_password),
        )
        db.add(student)
        db.flush()
        student_id = student.id
        db.add(StudentRosterEntry(
            nim=nim,
            full_name=student.full_name,
            program_study=student.program_study,
            angkatan=student.angkatan,
            is_active=True,
            registered_user_id=student.id,
            imported_by=admin_id,
            imported_at=datetime.now(timezone.utc).replace(tzinfo=None),
            registered_at=datetime.now(timezone.utc).replace(tzinfo=None),
        ))
        db.commit()
        old_token = create_access_token(student.nim, student.role, student.token_version)
        db.close()

        response = client.post(f'/api/admin/students/{nim}/reset-password', headers=headers)
        assert response.status_code == 200, response.text
        assert response.headers['cache-control'] == 'no-store, private'
        assert response.headers['pragma'] == 'no-cache'
        temporary = response.json()['temporary_password']
        assert len(temporary) >= 20
        assert client.post('/api/auth/login', json={'username': nim, 'password': old_password}).status_code == 401
        recovery = client.post('/api/auth/password/recover', json={
            'nim': nim,
            'current_password': temporary,
            'new_password': 'student-new-password-123',
        })
        assert recovery.status_code == 200, recovery.text
        assert recovery.headers['cache-control'] == 'no-store, private'
        assert recovery.headers['pragma'] == 'no-cache'
        assert client.post('/api/auth/login', json={'username': nim, 'password': temporary}).status_code == 401
        login = client.post('/api/auth/login', json={'username': nim, 'password': 'student-new-password-123'})
        assert login.status_code == 200
        assert login.json()['password_change_recommended'] is False
        assert client.get('/api/auth/me', headers={'Authorization': f'Bearer {old_token}'}).status_code == 401

        recovery_audit = SessionLocal()
        assert recovery_audit.query(AuditLog).filter(
            AuditLog.action == 'password_recovered',
            AuditLog.entity_id == str(student_id),
        ).count() == 1
        recovery_audit.close()

        db = SessionLocal()
        assert db.query(AuditLog).filter(
            AuditLog.action == 'student_password_reset_by_admin',
            AuditLog.entity_id == str(student_id),
        ).count() == 1
        db.close()

        # Isolate the limiter assertion from the login/recovery steps above.
        reset_login_rate_limit_state()
        # Repeated resets have their own limit, independent of login on the same IP.
        for _ in range(settings.login_rate_limit_attempts):
            repeated = client.post(f'/api/admin/students/{nim}/reset-password', headers=headers)
            assert repeated.status_code == 200, repeated.text
        blocked = client.post(f'/api/admin/students/{nim}/reset-password', headers=headers)
        assert blocked.status_code == 429
        assert int(blocked.headers['retry-after']) > 0
        for _ in range(settings.login_rate_limit_attempts):
            login = client.post('/api/auth/login', json={'username': nim, 'password': 'incorrect-password'})
            assert login.status_code == 401
        blocked_login = client.post('/api/auth/login', json={'username': nim, 'password': 'incorrect-password'})
        assert blocked_login.status_code == 429
        assert int(blocked_login.headers['retry-after']) > 0
    finally:
        if student_id is not None:
            db = SessionLocal()
            db.query(AuditLog).filter(
                AuditLog.action == 'student_password_reset_by_admin',
                AuditLog.entity_id == str(student_id),
            ).delete(synchronize_session=False)
            db.commit()
            db.close()
        _cleanup([nim], admin_id)
        client.close()



def test_student_roster_excel_import_creates_accounts():
    nim = f'XLSX{uuid4().hex[:12]}'
    client = TestClient(app)
    admin_id = None
    try:
        headers = _login_admin(client)
        db = SessionLocal()
        admin_id = db.query(User.id).filter(User.nim == 'admin').scalar()
        db.close()

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = 'Data Mahasiswa'
        worksheet.append(['NIM', 'Nama Lengkap', 'Program Studi', 'Angkatan'])
        worksheet.append([nim, 'Mahasiswa Excel Uji', 'STI', '2022'])
        worksheet['A2'].number_format = '@'
        buffer = BytesIO()
        workbook.save(buffer)

        imported = client.post(
            '/api/admin/student-roster/import',
            headers=headers,
            files={
                'file': (
                    'roster-mahasiswa.xlsx',
                    buffer.getvalue(),
                    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                )
            },
        )
        assert imported.status_code == 200, imported.text
        payload = imported.json()
        assert payload['imported'] == 1
        assert payload['created_accounts'] == 1
        assert payload['registered'] >= 1
        assert payload['waiting'] == 0
        assert payload['credentials'][0]['nim'] == nim

        template = client.get('/api/admin/student-roster/template.xlsx', headers=headers)
        assert template.status_code == 200
        assert template.headers['content-type'].startswith(
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        assert template.content[:2] == b'PK'
    finally:
        _cleanup([nim], admin_id)
        client.close()


def test_student_roster_import_rejects_duplicate_nim_atomically():
    nim = f'DUPROSTER{uuid4().hex[:8]}'
    client = TestClient(app)
    admin_id = None
    try:
        headers = _login_admin(client)
        db = SessionLocal()
        admin_id = db.query(User.id).filter(User.nim == 'admin').scalar()
        db.close()

        response = client.post(
            '/api/admin/student-roster/import',
            headers=headers,
            files={
                'file': (
                    'duplikat.csv',
                    _roster_csv([
                        [nim, 'Mahasiswa Duplikat', 'STI', '2022'],
                        [nim, 'Mahasiswa Duplikat', 'STI', '2022'],
                    ]),
                    'text/csv',
                )
            },
        )
        assert response.status_code == 422
        db = SessionLocal()
        assert db.query(StudentRosterEntry).filter(StudentRosterEntry.nim == nim).count() == 0
        assert db.query(User).filter(User.nim == nim).count() == 0
        db.close()
    finally:
        _cleanup([nim], admin_id)
        client.close()


def test_admin_can_import_one_hundred_student_accounts_in_one_batch():
    batch = uuid4().hex[:8].upper()
    nims = [f'ROSTER{batch}{index:03d}' for index in range(100)]
    rows = [
        [nim, f'Mahasiswa Roster Uji {index:03d}', 'Sistem dan Teknologi Informasi', '2022']
        for index, nim in enumerate(nims, start=1)
    ]
    client = TestClient(app)
    admin_id = None
    try:
        headers = _login_admin(client)
        db = SessionLocal()
        admin_id = db.query(User.id).filter(User.nim == 'admin').scalar()
        db.close()

        imported = client.post(
            '/api/admin/student-roster/import',
            headers=headers,
            files={'file': ('roster-100.csv', _roster_csv(rows), 'text/csv')},
        )
        assert imported.status_code == 200, imported.text
        payload = imported.json()
        assert payload['imported'] == 100
        assert payload['created'] == 100
        assert payload['created_accounts'] == 100
        assert payload['already_registered'] == 0
        assert payload['registered'] >= 100
        assert payload['waiting'] == 0
        assert len(payload['credentials']) == 100
        assert {item['nim'] for item in payload['credentials']} == set(nims)
        assert {item['temporary_password'] for item in payload['credentials']} == {settings.student_default_password}

        summary = client.get('/api/admin/student-roster', headers=headers)
        assert summary.status_code == 200
        assert summary.json()['registered'] >= 100
        assert summary.json()['waiting'] == 0
        assert summary.json()['target_reached'] is True

        db = SessionLocal()
        roster_rows = db.query(StudentRosterEntry).filter(StudentRosterEntry.nim.in_(nims)).all()
        student_rows = db.query(User).filter(User.nim.in_(nims)).all()
        assert len(roster_rows) == 100
        assert len(student_rows) == 100
        assert all(row.registered_user_id is not None for row in roster_rows)
        assert all(row.registration_code_hash is None for row in roster_rows)
        assert {row.id for row in student_rows} == {row.registered_user_id for row in roster_rows}
        assert all(row.role == 'mahasiswa' for row in student_rows)
        db.close()
    finally:
        _cleanup(nims, admin_id)
        client.close()
