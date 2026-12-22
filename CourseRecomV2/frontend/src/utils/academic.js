export const GRADE_POINTS = {
  A: 4, 'A-': 3.7, 'B+': 3.3, B: 3, 'B-': 2.7,
  'C+': 2.3, C: 2, 'C-': 1.7, D: 1, E: 0, F: 0,
};

export function khsGpa(courses, ipsAverage) {
  if (ipsAverage == null) return null;
  const latest = new Map();
  for (const course of courses || []) {
    const code = course.code.trim().toUpperCase();
    const previous = latest.get(code);
    if (!previous || Number(course.semester) >= Number(previous.semester)) latest.set(code, course);
  }
  if (latest.size === courses?.length) return ipsAverage;
  let points = 0;
  let credits = 0;
  for (const course of latest.values()) {
    credits += Number(course.sks);
    points += Number(course.sks) * GRADE_POINTS[course.grade.trim().toUpperCase()];
  }
  return credits > 0 && Number.isFinite(points) ? Number((points / credits).toFixed(2)) : ipsAverage;
}

export function isMandatoryCourse(course, semester = course.semester) {
  if (typeof course.mandatory === 'boolean') return course.mandatory;
  for (const label of [course.category, course.description]) {
    if (!label) continue;
    if (/^\s*(?:mata kuliah )?wajib\s*$/i.test(label)) return true;
    const matches = [...label.matchAll(/\bwajib\s+semester\s+(\d+)\b/gi)];
    if (matches.length) return matches.some(match => Number(match[1]) === Number(semester));
  }
  return false;
}
