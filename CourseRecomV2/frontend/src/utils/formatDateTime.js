export function formatWibDateTime(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return 'Tanggal tidak valid';
  return date.toLocaleString('id-ID', { timeZone: 'Asia/Jakarta' });
}
