import assert from 'node:assert/strict';
import test from 'node:test';
import { isMandatoryCourse, khsGpa } from './academic.js';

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
