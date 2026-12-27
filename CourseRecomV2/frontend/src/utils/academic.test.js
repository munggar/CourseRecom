import assert from 'node:assert/strict';
import test from 'node:test';
import { courseIsAvailableForSelection, isMandatoryCourse, khsGpa } from './academic.js';
import { canonicalProgramName } from '../data/programInterests.js';

test('KHS preview uses latest grade weighted by credits after a repeat', () => {
  const courses = [
    { code: 'IF101', semester: 1, grade: 'A', sks: 3 },
    { code: 'IF102', semester: 1, grade: 'B', sks: 2 },
  ];
  assert.equal(khsGpa(courses, 3.45), 3.45);
  courses.unshift({ code: 'IF101', semester: 2, grade: 'E', sks: 3 });
  assert.equal(khsGpa(courses, 1.8), 1.2);
});

test('KPRS locks only the semester named in a mandatory label', () => {
  for (const field of ['category', 'description']) {
    const course = { semester: 3, [field]: 'Wajib Semester 5' };
    assert.equal(isMandatoryCourse(course, 5), true);
    assert.equal(isMandatoryCourse(course, 6), false);
  }
  assert.equal(isMandatoryCourse({ description: 'Algoritma wajib lulus' }, 5), false);
});

test('optional course type overrides a contradictory mandatory note', () => {
  assert.equal(isMandatoryCourse({ category: 'Matkul Pengayaan / Bahasa', description: 'Wajib Semester 5' }, 5), false);
  assert.equal(isMandatoryCourse({ category: 'Matkul Pengayaan / Bahasa', mandatory: true }, 5), true);
  assert.equal(isMandatoryCourse({ category: 'Matkul Pengayaan / Bahasa', mandatory: false }, 5), false);
  assert.equal(isMandatoryCourse({ category: 'Peminatan Kecerdasan Bisnis', description: 'Wajib Semester 6' }, 6), false);
  assert.equal(isMandatoryCourse({ category: 'Pilihan Prodi', description: 'Wajib Semester 7' }, 7), false);
});

test('curriculum visibility follows semester and selected specialization rules', () => {
  const enrichment = { category: 'Matkul Pengayaan', description: 'Dapat diambil semester 3/5/7' };
  const business = { category: 'Peminatan Kecerdasan Bisnis' };
  const management = { category: 'Peminatan Manajemen SI' };
  const programChoice = { category: 'Pilihan Prodi' };
  assert.equal(courseIsAvailableForSelection(enrichment, 3, 'Kecerdasan Bisnis'), false);
  assert.equal(courseIsAvailableForSelection(enrichment, 5, 'Kecerdasan Bisnis'), true);
  assert.equal(courseIsAvailableForSelection(business, 6, 'Kecerdasan Bisnis'), true);
  assert.equal(courseIsAvailableForSelection(business, 6, 'Manajemen Sistem Informasi'), false);
  assert.equal(courseIsAvailableForSelection(management, 6, 'Manajemen Sistem Informasi'), true);
  assert.equal(courseIsAvailableForSelection(programChoice, 7, 'Kecerdasan Bisnis'), false);
});

test('program names accept canonical names with labels and abbreviations', () => {
  assert.equal(canonicalProgramName('Program Studi Sistem dan Teknologi Informasi (STI)'), 'Sistem dan Teknologi Informasi');
  assert.equal(canonicalProgramName('Teknik Informatika (TI)'), 'Teknik Informatika');
  assert.equal(canonicalProgramName('Prodi Teknik Mesin (TM)'), 'Teknik Mesin');
  assert.equal(canonicalProgramName('Teknik Elektro (TE)'), 'Teknik Elektro');
});
