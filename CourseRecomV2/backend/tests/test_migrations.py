from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from pathlib import Path

ALEMBIC_INI = Path(__file__).resolve().parent.parent / 'alembic.ini'


def _upgrade(database_url, revision='head'):
    config = Config(ALEMBIC_INI)
    config.set_main_option('sqlalchemy.url', database_url.replace('%', '%%'))
    config.set_main_option('script_location', str(ALEMBIC_INI.parent / 'alembic'))
    command.upgrade(config, revision)


def test_sti_schedule_upgrade_preserves_admin_edits(tmp_path):
    database_url = f"sqlite:///{(tmp_path / 'schedule.sqlite').as_posix()}"
    _upgrade(database_url, '20261207_08')
    engine = create_engine(database_url)
    with engine.begin() as connection:
        connection.execute(text("UPDATE courses SET description='Pilihan prodi' WHERE code='03045051'"))
    _upgrade(database_url, '20261222_09')
    with engine.connect() as connection:
        notes = dict(connection.execute(text('SELECT code, description FROM courses')).all())
        assert notes['03045051'] == 'Pilihan prodi'
        assert notes['03045052'].startswith('Wajib Semester 5\nKRS 19 November')
        assert 'Wajib' not in notes['03045097']
    _upgrade(database_url)
    with engine.connect() as connection:
        notes = dict(connection.execute(text('SELECT code, description FROM courses')).all())
        assert notes['03045051'] == 'Pilihan prodi'
        assert notes['03045097'].startswith('Wajib Semester 5')
    engine.dispose()


def _create_legacy_database(database_url, *, orphan=False):
    engine = create_engine(database_url)
    with engine.begin() as connection:
        connection.execute(text(
            'CREATE TABLE users ('
            'id INTEGER PRIMARY KEY, nim VARCHAR(20) NOT NULL UNIQUE, '
            'full_name VARCHAR(120) NOT NULL, role VARCHAR(20) NOT NULL, '
            'email VARCHAR(120), username VARCHAR(120), '
            'program_study VARCHAR(120), angkatan VARCHAR(20), '
            'password_hash VARCHAR(255) NOT NULL, is_active BOOLEAN, '
            'semester INTEGER, ipk FLOAT, sks_lulus INTEGER, '
            'sks_sisa INTEGER, kuota_sks INTEGER, interests VARCHAR(255))'
        ))
        connection.execute(text(
            'CREATE TABLE courses ('
            'id INTEGER PRIMARY KEY, code VARCHAR(20) NOT NULL UNIQUE, '
            'name VARCHAR(120) NOT NULL, sks INTEGER NOT NULL, semester INTEGER NOT NULL, '
            'category VARCHAR(60) NOT NULL, description TEXT, day VARCHAR(20), '
            'time VARCHAR(60), prerequisite_codes VARCHAR(255), is_active BOOLEAN)'
        ))
        connection.execute(text(
            'CREATE TABLE student_records ('
            'id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES users(id), '
            'course_code VARCHAR(20) NOT NULL, grade VARCHAR(2) NOT NULL)'
        ))
        connection.execute(text(
            'CREATE TABLE khs_documents ('
            'id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES users(id), '
            'filename VARCHAR(255) NOT NULL, sha256 VARCHAR(64) NOT NULL, '
            'status VARCHAR(20) NOT NULL, parsed_data TEXT NOT NULL, '
            'created_at DATETIME NOT NULL)'
        ))
        connection.execute(text(
            "INSERT INTO users "
            "(id, nim, full_name, role, username, program_study, angkatan, "
            "password_hash, is_active) VALUES "
            "(1, 'LEGACY1', 'Legacy Student', 'mahasiswa', 'LEGACY1', "
            "'Sistem dan Teknologi Informasi', '2022', 'legacy-password-hash', 1)"
        ))
        connection.execute(text(
            "INSERT INTO users "
            "(id, nim, full_name, role, username, program_study, angkatan, "
            "password_hash, is_active) VALUES "
            "(2, 'LEGACY2', 'Incomplete Legacy Student', 'mahasiswa', 'LEGACY2', "
            "NULL, '2022', 'incomplete-password-hash', 1)"
        ))
        connection.execute(text(
            "INSERT INTO users "
            "(id, nim, full_name, role, username, program_study, angkatan, "
            "password_hash, is_active) VALUES "
            "(3, 'LEGACY3', 'Inactive Legacy Student', 'mahasiswa', 'LEGACY3', "
            "'Sistem dan Teknologi Informasi', '2022', 'inactive-password-hash', 0)"
        ))
        connection.execute(text(
            "INSERT INTO users "
            "(id, nim, full_name, role, username, program_study, angkatan, "
            "password_hash, is_active) VALUES "
            "(4, 'LEGACYDOSEN', 'Legacy Lecturer', 'dosen', 'LEGACYDOSEN', "
            "'Sistem dan Teknologi Informasi', '2022', 'lecturer-password-hash', 1)"
        ))
        connection.execute(text(
            "INSERT INTO courses (id, code, name, sks, semester, category) "
            "VALUES (1, 'LEG001', 'Legacy Course', 3, 1, 'Wajib')"
        ))
        connection.execute(text(
            'INSERT INTO student_records (id, student_id, course_code, grade) '
            f"VALUES (1, {99 if orphan else 1}, 'LEG001', 'A')"
        ))
        connection.execute(text(
            "INSERT INTO khs_documents "
            "(id, student_id, filename, sha256, status, parsed_data, created_at) "
            "VALUES (1, 1, 'legacy.pdf', 'a', 'confirmed', '{}', CURRENT_TIMESTAMP)"
        ))
    engine.dispose()


def test_fresh_migration_is_repeatable_and_creates_constraints(tmp_path):
    database_url = f"sqlite:///{(tmp_path / 'fresh.sqlite').as_posix()}"
    _upgrade(database_url)
    _upgrade(database_url)

    engine = create_engine(database_url)
    inspector = inspect(engine)
    assert 'kprs_requests' in inspector.get_table_names()
    assert 'advisor_course_feedback' in inspector.get_table_names()
    assert 'student_roster_entries' in inspector.get_table_names()
    assert {'nim', 'full_name', 'program_study', 'angkatan', 'registration_code_hash', 'registered_user_id'} <= {
        column['name'] for column in inspector.get_columns('student_roster_entries')
    }
    roster_unique_columns = {
        name
        for constraint in inspector.get_unique_constraints('student_roster_entries')
        for name in constraint['column_names']
    }
    roster_unique_index_columns = {
        name
        for index in inspector.get_indexes('student_roster_entries')
        if index['unique']
        for name in index['column_names']
    }
    assert {'registered_user_id'} <= roster_unique_columns
    assert 'nim' in roster_unique_columns | roster_unique_index_columns
    assert 'advisor_id' in {
        column['name'] for column in inspector.get_columns('users')
    }
    assert any(
        index['name'] == 'uq_study_plans_one_pending_per_student'
        for index in inspector.get_indexes('study_plans')
    )
    assert inspector.get_foreign_keys('student_records')
    assert {'lecturer_name'} <= {
        column['name'] for column in inspector.get_columns('course_classes')
    }
    assert {'default_class_name', 'default_lecturer_name'} <= {
        column['name'] for column in inspector.get_columns('courses')
    }
    with engine.connect() as connection:
        seeded_rooms = connection.execute(text(
            "SELECT code, capacity, is_active FROM rooms WHERE code IN ('FT301', 'FT401', 'FTTI1', 'FTTI2') ORDER BY code"
        )).all()
        assert len(seeded_rooms) == 4
        core = connection.execute(text(
            "SELECT code FROM courses WHERE semester=5 AND description LIKE 'Wajib Semester 5%'"
        )).scalars()
        assert set(core) == {'03045008', '03045050', '03045051', '03045052', '03045053', '03045016', '03045097', '03045104'}
        assert all(row[1] == 35 and row[2] for row in seeded_rooms)
        assert connection.execute(text(
            "SELECT COUNT(*) FROM course_classes WHERE course_code IN "
            "('03045008','03045104','03045097','03045016','03045051','03045050','03045053','03045052','03045037')"
        )).scalar_one() == 11
        assert connection.execute(text(
            "SELECT COUNT(*) FROM courses WHERE code IN ('03035975','03035989','03035984','03035983')"
        )).scalar_one() == 4
    engine.dispose()


def test_legacy_migration_preserves_academic_history_and_backfills_access_roster(tmp_path):
    database_url = f"sqlite:///{(tmp_path / 'legacy.sqlite').as_posix()}"
    _create_legacy_database(database_url)
    _upgrade(database_url)

    engine = create_engine(database_url)
    with engine.connect() as connection:
        assert connection.execute(text(
            'SELECT nim FROM users WHERE id = 1'
        )).scalar_one() == 'LEGACY1'
        assert connection.execute(text(
            'SELECT course_code, grade FROM student_records WHERE id = 1'
        )).one() == ('LEG001', 'A')
        assert connection.execute(text(
            'SELECT filename FROM khs_documents WHERE id = 1'
        )).scalar_one() == 'legacy.pdf'

        legacy_roster = connection.execute(text(
            "SELECT nim, registered_user_id, registration_mode, student_type, "
            "self_registration_eligible, academic_status, verified_at, "
            "registration_source, registered_at "
            "FROM student_roster_entries WHERE nim = 'LEGACY1'"
        )).one()
        assert legacy_roster.nim == 'LEGACY1'
        assert legacy_roster.registered_user_id == 1
        assert legacy_roster.registration_mode == 'legacy_migration'
        assert legacy_roster.student_type == 'legacy_existing'
        assert legacy_roster.self_registration_eligible in (False, 0)
        assert legacy_roster.academic_status == 'legacy_migrated'
        assert legacy_roster.verified_at is None
        assert legacy_roster.registration_source == 'legacy_migration'
        assert legacy_roster.registered_at is not None

        incomplete_roster = connection.execute(text(
            "SELECT nim, registered_user_id, registration_mode, academic_status, "
            "program_study, angkatan FROM student_roster_entries WHERE nim = 'LEGACY2'"
        )).one()
        assert incomplete_roster.nim == 'LEGACY2'
        assert incomplete_roster.registered_user_id == 2
        assert incomplete_roster.registration_mode == 'legacy_migration'
        assert incomplete_roster.academic_status == 'legacy_needs_review'
        assert incomplete_roster.program_study == 'Belum diverifikasi'
        assert incomplete_roster.angkatan == '2022'

        assert connection.execute(text(
            "SELECT COUNT(*) FROM student_roster_entries "
            "WHERE nim IN ('LEGACY3', 'LEGACYDOSEN')"
        )).scalar_one() == 0
        # Existing credentials and session versions are not part of the backfill.
        assert connection.execute(text(
            "SELECT password_hash FROM users WHERE id = 1"
        )).scalar_one() == 'legacy-password-hash'
        assert connection.execute(text(
            "SELECT password_hash FROM users WHERE id = 2"
        )).scalar_one() == 'incomplete-password-hash'

    assert {'semester', 'grade_point', 'is_passed'} <= {
        column['name'] for column in inspect(engine).get_columns('student_records')
    }
    assert {'content', 'updated_at'} <= {
        column['name'] for column in inspect(engine).get_columns('khs_documents')
    }
    assert 'student_roster_entries' in inspect(engine).get_table_names()
    assert any(
        foreign_key['constrained_columns'] == ['advisor_id']
        and foreign_key['referred_table'] == 'users'
        for foreign_key in inspect(engine).get_foreign_keys('users')
    )
    engine.dispose()


def test_migration_reports_orphans_without_deleting_them(tmp_path):
    database_url = f"sqlite:///{(tmp_path / 'orphan.sqlite').as_posix()}"
    _create_legacy_database(database_url, orphan=True)

    try:
        _upgrade(database_url)
    except RuntimeError as exc:
        assert 'Orphaned foreign-key values detected' in str(exc)
        assert 'samples=[99]' in str(exc)
    else:
        raise AssertionError('Migration should report, not silently accept, orphaned history.')

    engine = create_engine(database_url)
    with engine.connect() as connection:
        assert connection.execute(text(
            'SELECT student_id FROM student_records WHERE id = 1'
        )).scalar_one() == 99
    engine.dispose()
