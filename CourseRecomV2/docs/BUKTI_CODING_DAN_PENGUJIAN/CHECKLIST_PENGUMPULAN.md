# Checklist QA dan Pengumpulan — CourseRecom (1 Desember 2026)

| No. | Persyaratan | Bukti saat ini | Status | Tindak lanjut |
|---:|---|---|---|---|
| 1 | Identitas dan alasan pemilihan fitur | Dokumentasi fitur CourseRecom | Tersedia | Lengkapi identitas penguji dan kelompok secara manual. |
| 2 | User story dan acceptance criteria | Dokumentasi fitur CourseRecom | Tersedia | Pastikan sesuai scope tugas kelas. |
| 3 | Input, proses, penyimpanan, output | Dokumentasi fitur dan source/API | Tersedia | Lengkapi screenshot UI bila diambil. |
| 4 | Minimal lima skenario pengujian | Formulir QA terisi dan laporan QA | Tersedia | Lakukan walkthrough manual tambahan. |
| 5 | Alur utama mahasiswa sampai review KRS | Backend workflow tests; browser smoke baru sampai halaman Upload KHS | Tersedia sebagian | Lakukan E2E browser penuh pada staging. |
| 6 | Input valid | Pytest dan Playwright manual registration/roster import | Tersedia | Tambahkan screenshot visual jika diperlukan. |
| 7 | Input kosong/tidak valid | Pytest validasi API dan KPRS | Tersedia sebagian | Lengkapi screenshot pesan validasi UI. |
| 8 | Kondisi error/recovery | RBAC, validasi wajib, konflik kapasitas, cancellation | Tersedia sebagian | Database outage dan upstream failure belum diuji. |
| 9 | Retest setelah perbaikan | 124 pytest passed; lint/build/browser smoke lulus | Tersedia | Retest visual BUG-CR-003 masih diperlukan. |
| 10 | Daftar bug dan reproduksi | BUG_DAN_PERBAIKAN.md | Tersedia | Pantau temuan baru setelah browser walkthrough. |
| 11 | Penyebab dan tindakan perbaikan | Bug log dan PR #39 | Tersedia | Review diff sebelum merge. |
| 12 | Panduan menjalankan aplikasi | README dan PANDUAN_DEMONSTRASI.md | Tersedia | Walkthrough dengan pengguna belum dilakukan. |
| 13 | Data sintetis demonstrasi | Fixture pytest dan Playwright | Tersedia | Gunakan hanya data sintetis saat demo. |
| 14 | Screenshot bukti minimum | Belum ada gambar tersimpan dalam folder screenshots | Perlu verifikasi manual | Ambil screenshot dari aplikasi yang benar-benar berjalan; jangan gunakan mockup. |
| 15 | Potongan kode utama | Source repository | Tersedia | Ambil potongan yang sesuai fitur bila diwajibkan dosen. |
| 16 | Bukti test backend | GitHub Actions run 46599220861 | Lulus | Simpan link run bersama paket. |
| 17 | Bukti lint/build frontend | GitHub Actions run 46599220861 | Lulus | Simpan link run bersama paket. |
| 18 | Bug sebelum/perbaikan | Diff PR #39 dan regression tests | Tersedia sebagian | Tidak tersedia screenshot sebelum/perbaikan. |
| 19 | PostgreSQL production integration | Belum diuji pada PostgreSQL nyata | Belum diuji | Jalankan pada staging/DB uji, bukan database live. |
| 20 | Responsive dan production E2E | Belum diuji penuh | Belum diuji | Uji viewport desktop, tablet, mobile dan alur setelah login. |

## File dokumentasi
- `CourseRecom_QA_Complete_Report.md`
- `HASIL_PENGUJIAN.md`
- `BUG_DAN_PERBAIKAN.md`
- `HASIL_PEMERIKSAAN_TEKNIS.md`
- `ATURAN_AKADEMIK_KRS_KPRS.md`
- Formulir DOCX QA disediakan sebagai file terpisah untuk pengumpulan.

## Batasan bukti
Browser E2E lulus pada aplikasi lokal/SQLite dalam CI; hal itu bukan browser E2E production. Tidak ada perubahan database production atau deploy Render. Screenshot UI aktual belum tersimpan. Jangan mengklaim responsive, PostgreSQL nyata, OCR end-to-end, atau kesiapan production penuh sebelum diuji.
