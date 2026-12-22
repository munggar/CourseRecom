export function formatWibDateTime(value) {
  // Historical API responses stored UTC without an explicit offset.
  const naiveUtc = typeof value === 'string' && /^\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d(?:\.\d+)?)?$/.test(value);
  const date = new Date(naiveUtc ? value.replace(' ', 'T') + 'Z' : value);
  if (Number.isNaN(date.getTime())) return 'Tanggal tidak valid';
  return date.toLocaleString('id-ID', { timeZone: 'Asia/Jakarta' });
}
