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
  if (/\b(?:pengayaan|peminatan|pilihan)\b/i.test(String(course.category || ''))) return false;
  if (typeof course.mandatory === 'boolean') return course.mandatory;
  for (const label of [course.category, course.description]) {
    if (!label) continue;
    if (/^\s*(?:mata kuliah )?wajib\s*$/i.test(label)) return true;
    const matches = [...label.matchAll(/\bwajib\s+semester\s+(\d+)\b/gi)];
    if (matches.length) return matches.some(match => Number(match[1]) === Number(semester));
  }
  return false;
}

export function courseIsAvailableForSelection(course, semester, interests = '') {
  const term = Number(semester);
  const category = String(course.category || '').trim().toLowerCase();
  const normalize = (value) => String(value || '').trim().toLowerCase().replace(/\s+/g, ' ');
  if (term >= 1 && term <= 4) return isMandatoryCourse(course, term);
  if (term < 5 || term > 8) return false;
  if (category.includes('pengayaan')) return true;
  if (category.startsWith('peminatan ')) {
    const chosen = String(interests || '').split(',').map(normalize).filter(Boolean);
    if (category.includes('kecerdasan bisnis')) return chosen.some((interest) => interest.includes('kecerdasan bisnis'));
    if (category.includes('manajemen si') || category.includes('manajemen sistem informasi')) {
      return chosen.some((interest) => interest.includes('manajemen sistem informasi') || interest === 'manajemen si');
    }
    const label = category.replace(/^peminatan\s+/, '').replace(/\s*\([^)]*\)\s*$/, '').trim();
    return chosen.some((interest) => label.includes(interest) || interest.includes(label));
  }
  if (/\b(?:praktik|magang|tugas akhir|skripsi)\b/.test(category)) return true;
  return isMandatoryCourse(course, term);
}
