import json
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.database import SessionLocal
from app.deps import create_access_token
from app.main import app
from app.models import AuditLog, Course, KhsDocument, StudentRecord, StudentRosterEntry, SystemSetting, User
from app.services.academic import validate_course_selection
from app.services.course_catalog import STI_PROGRAM
from app.services.recommendation import (
    _additional_prerequisite_blocks, build_recommendation_result, course_scope, is_mandatory_course,
)
from app.services.time_utils import WIB, utc_now, utc_now_naive


def test_sti_catalog_offers_all_eight_semesters():
    with SessionLocal() as db:
        courses = db.query(Course).filter_by(program_study=STI_PROGRAM, is_active=True).all()
        assert len(courses) == 83
        assert [sum(str(term) in course.available_semesters.split(',') for course in courses)
                for term in range(1, 9)] == [8, 9, 29, 9, 28, 9, 30, 1]
        other_program = User(program_study='Teknik Mesin')
        assert not db.query(Course).filter(course_scope(other_program), Course.code == '03045018').first()
        codes = {course.code for course in courses}
        for course in courses:
            dependencies = set(filter(None, (course.prerequisite_codes or '').split(',')))
            assert dependencies <= codes - {course.code}, course.code


def test_sti_progression_and_elective_rules():
    with SessionLocal() as db:
        now = utc_now_naive()
        active = db.get(SystemSetting, 'active_academic_year')
        year = active.value.split('/')[0] if active else str(utc_now(WIB).year)
        student = User(nim='QA' + uuid4().hex[:10], full_name='Uji STI', semester=1,
                       angkatan=year, program_study=STI_PROGRAM, interests='Kecerdasan Bisnis',
                       password_hash='unused')
        db.add(student)
        db.flush()
        assert build_recommendation_result(db, student)['status'] == 'khs_required'
        db.add(StudentRosterEntry(nim=student.nim, full_name=student.full_name, angkatan=year,
                                  program_study=STI_PROGRAM, registered_user_id=student.id,
                                  imported_at=now, verified_at=now))
        db.flush()
        for term, (count, credits) in enumerate([(8, 18), (9, 19), (9, 19), (9, 21),
                                                   (6, 13), (5, 9), (5, 14), (0, 0)], 1):
            result = build_recommendation_result(db, student)
            assert result['target_semester'] == term
            required = result['mandatory_courses']
            assert len(required) == count, [item['code'] for item in required]
            assert sum(item['sks'] for item in required) == credits
            assert not [item['reason_block'] for item in required if not item['valid']]
            choices = {item['code']: item for item in result['recommendations']}
            selected = [item['code'] for item in required]
            if term in (5, 7):
                assert '03045078' in choices
            if term == 3:
                assert '03045078' not in choices
            if term == 5:
                selected.extend(['03045087', '03045088'])
            if term == 6:
                assert '03045062' in choices
                assert '03045064' not in choices
                assert '03045066' not in choices
                selected.append('03045062')
            if term == 7:
                assert '03045061' in choices
                assert '03045063' not in choices
                assert not {'03045071', '03045072', '03045073'} & choices.keys()
                selected.append('03045061')
            if term == 8:
                assert '03045038' not in choices
                thesis_rejection = next(item['reason_block'] for item in result['rejected']
                                        if item['code'] == '03045038')
                assert '03045036' in thesis_rejection or 'proposal' in thesis_rejection.lower()
                break
            courses = validate_course_selection(db, student, selected, term, allow_missing_classes=True)
            assert sum(item['sks'] for item in courses) <= result['profile']['kuota_sks']
            if term == 8:
                assert courses[0]['sks'] == 6
                break
            db.add_all(StudentRecord(student_id=student.id, course_code=item['code'], semester=term,
                                     sks=item['sks'], grade='A', is_passed=True) for item in courses)
            student.semester = term
            student.ipk = 4.0
            db.add(KhsDocument(student_id=student.id, filename='uji.pdf', sha256='a' * 64,
                               status='confirmed', created_at=now,
                               parsed_data=json.dumps({'metadata': {'current_semester': term, 'ipk': 4.0}})))
            db.flush()


def test_sti_internship_and_thesis_boundaries():
    with SessionLocal() as db:
        internship = db.query(Course).filter_by(code='03045036').one().prerequisite_text
        thesis = db.query(Course).filter_by(code='03045038').one().prerequisite_text
        student = User(ipk=2.75, proposal_passed_at=utc_now_naive())
        assert _additional_prerequisite_blocks(internship, student, [], 100)
        assert not _additional_prerequisite_blocks(internship, student, [], 101)
        pk_record = StudentRecord(course_code='03045036', grade='B', semester=6)
        assert _additional_prerequisite_blocks(thesis, student, [], 108)
        assert not _additional_prerequisite_blocks(thesis, student, [pk_record], 108)
        grades = [StudentRecord(course_code=code, grade='D', semester=1) for code in ['X', 'Y']]
        assert 'Jumlah nilai D melebihi batas maksimal 1 mata kuliah' in _additional_prerequisite_blocks(
            thesis, student, [pk_record, *grades], 108,
        )
        grades.append(StudentRecord(course_code='X', grade='B', semester=2))
        assert not _additional_prerequisite_blocks(thesis, student, [pk_record, *grades], 108)
        assert 'Syarat minimal 75% SKS' in _additional_prerequisite_blocks(thesis, student, [pk_record, *grades], 107)[0]
        student.ipk = 2.74
        assert any('IPK minimal 2.75' in block for block in _additional_prerequisite_blocks(thesis, student, [pk_record, *grades], 108))
        student.ipk = 2.75
        student.proposal_passed_at = None
        assert any('proposal' in block.lower() for block in _additional_prerequisite_blocks(thesis, student, [pk_record, *grades], 108))


def test_sti_eligible_student_can_reach_six_credit_thesis_selection():
    with SessionLocal() as db:
        now = utc_now_naive()
        nim = 'TH' + uuid4().hex[:10].upper()
        student = User(
            nim=nim, full_name='Uji Skripsi Layak', semester=7, program_study=STI_PROGRAM,
            ipk=2.75, proposal_passed_at=now, password_hash='unused',
        )
        db.add(student)
        db.flush()
        completed_courses = db.query(Course).filter(
            Course.program_study == STI_PROGRAM,
            Course.is_active.is_(True),
            Course.semester <= 7,
        ).all()
        mandatory_courses = [course for course in completed_courses if is_mandatory_course(course, course.semester)]
        assert sum(course.sks for course in mandatory_courses) >= 108
        pk = db.query(Course).filter_by(code='03045036').one()
        db.add_all(
            StudentRecord(
                student_id=student.id, course_code=course.code, course_name=course.name,
                semester=course.semester, sks=course.sks, grade='A', is_passed=True,
            )
            for course in mandatory_courses
        )
        if pk.code not in {course.code for course in mandatory_courses}:
            db.add(StudentRecord(
                student_id=student.id, course_code=pk.code, course_name=pk.name,
                semester=7, sks=pk.sks, grade='A', is_passed=True,
            ))
        db.add(KhsDocument(
            student_id=student.id, filename='khs-sintetis.pdf', sha256='a' * 64,
            status='confirmed', created_at=now,
            parsed_data=json.dumps({'metadata': {'current_semester': 7, 'ipk': 2.75}}),
        ))
        db.flush()

        result = build_recommendation_result(db, student)
        thesis = next((item for item in result['recommendations'] if item['code'] == '03045038'), None)
        assert thesis is not None, next(item for item in result['rejected'] if item['code'] == '03045038')['reason_block']
        assert result['target_semester'] == 8
        assert thesis['valid'] is True
        assert thesis['sks'] == 6
        selected = validate_course_selection(db, student, ['03045038'], 8, allow_missing_classes=True)
        assert len(selected) == 1
        assert selected[0]['code'] == '03045038'
        assert selected[0]['sks'] == 6


def test_japanese_enrichment_mandatory_status_waits_for_program_policy(monkeypatch):
    japanese = {
        'code': '03045097', 'semester': 5,
        'category': 'Pengayaan / Bahasa', 'description': 'Wajib Semester 5',
    }
    monkeypatch.setattr(settings, 'sti_semester_five_japanese_mandatory', False)
    assert not is_mandatory_course(japanese, 5)
    monkeypatch.setattr(settings, 'sti_semester_five_japanese_mandatory', True)
    assert is_mandatory_course(japanese, 5)
    assert not is_mandatory_course(japanese, 6)


def test_proposal_verification_requires_admin_and_records_changes():
    with SessionLocal() as db, TestClient(app) as client:
        student = User(nim='PV' + uuid4().hex[:10], full_name='Uji proposal', password_hash='unused',
                       program_study=STI_PROGRAM)
        db.add(student)
        db.commit()
        path = f'/api/admin/students/{student.nim}/proposal'
        logs = db.query(AuditLog).filter_by(action='proposal_verification', entity_id=str(student.id))
        try:
            headers = {'Authorization': 'Bearer ' + create_access_token(student.nim, 'mahasiswa')}
            assert client.put(path, headers=headers, json={'passed': True}).status_code == 403
            headers = {'Authorization': 'Bearer ' + create_access_token('admin', 'admin')}
            for passed in [True, True, False]:
                response = client.put(path, headers=headers, json={'passed': passed})
                assert response.status_code == 200, response.text
                db.refresh(student)
                assert (student.proposal_passed_at is not None) == passed
            assert logs.count() == 2
        finally:
            logs.delete(synchronize_session=False)
            db.delete(student)
            db.commit()
