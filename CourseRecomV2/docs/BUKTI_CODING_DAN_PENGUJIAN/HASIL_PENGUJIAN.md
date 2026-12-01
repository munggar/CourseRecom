# Hasil Pengujian CourseRecom — 1 Desember 2026

## Lingkup bukti
Pengujian lanjutan dilakukan pada branch `fix/mandatory-krs-kprs-20261201`, commit `cd2b5d1b3a65c48ae8b7f49694cf2fa5b7894980`, PR #39. CI run: [46599220861](https://github.com/munggar/CourseRecom/actions/runs/46599220861).

## Bukti perintah dan hasil
| Pemeriksaan | Hasil |
|---|---|
| `python -m pytest -q` | **124 passed, 22 warnings, 51.68s** |
| `npm run lint` | Lulus |
| `npm run build` | Lulus |
| Playwright Chromium browser smoke | Lulus — “CourseRecom browser E2E smoke checks passed.” |
| Submission package validation | Lulus |

Semua 4 job pada workflow terbaru lulus: backend-tests, frontend-checks, browser-e2e, dan submission-package.

## Browser smoke yang benar-benar dijalankan
Playwright menjalankan frontend/backend lokal dengan SQLite sementara, bukan production:
1. Login Admin Prodi.
2. Memastikan cookie sesi HttpOnly dan tidak ada JWT di localStorage.
3. Membuka Kelas & Jadwal dan mengunduh template XLSX.
4. Mengimpor roster sintetis, membuat akun mahasiswa, dan mengunduh kredensial awal.
5. Logout dan memeriksa cookie dibersihkan.
6. Login mahasiswa hasil impor dan membuka Upload KHS.
7. Registrasi manual mahasiswa kedua tanpa kode registrasi, lalu login.
8. Tidak ada page error JavaScript.

## KPRS dan mata kuliah wajib
- KPRS yang menghilangkan mata kuliah wajib harus ditolak HTTP 422. Ini perilaku yang benar menurut aturan akademik.
- Fixture test lama diperbaiki supaya skenario valid tetap mengirim seluruh mata kuliah wajib bersama perubahan mata kuliah pilihan.
- Workflow test yang lulus memeriksa omission wajib, valid submission, validasi ulang prasyarat, kapasitas, cancellation, advisor approval, dan audit trail.
- Mata kuliah wajib dipisahkan dari rekomendasi ML; rekomendasi hanya untuk nonwajib yang valid.
- Tampilan rekomendasi/draft terkunci masih perlu retest visual di browser dengan data KHS.

## Sepuluh skenario QA
| No. | Skenario | Status |
|---:|---|---|
| 1 | Membuka / menjalankan aplikasi | Lulus |
| 2 | Alur utama mahasiswa sampai persetujuan KRS di production | Tidak diuji |
| 3 | Data valid | Lulus |
| 4 | Input tidak valid/kosong | Lulus |
| 5 | Navigasi smoke browser | Lulus |
| 6 | RBAC / akses peran | Lulus |
| 7 | Walkthrough panduan pengguna | Tidak diuji |
| 8 | Rekomendasi ML dan pemisahan mata kuliah wajib | Lulus pada backend/build; visual belum E2E |
| 9 | Workflow KRS/KPRS / Dosen PA | Lulus pada backend integration |
| 10 | Admin roster/catalog | Lulus pada backend/browser smoke |

Rekap: **8 lulus, 0 gagal, 2 tidak diuji**.

## Temuan
- **BUG-CR-001:** fixture/ekspektasi test KPRS lama menghilangkan mata kuliah wajib. Backend 422 benar; fixture diperbaiki dan regression suite lulus.
- **BUG-CR-002:** selector aksesibilitas input Angkatan dibuat stabil menggunakan aria-label; browser smoke lulus.
- **BUG-CR-003:** kartu mata kuliah wajib di bagian rekomendasi dihapus; visual retest halaman rekomendasi dan draft masih belum dilakukan.

## Belum diverifikasi
- Login dan alur penuh sesudah login pada production Render.
- PostgreSQL nyata, migrasi/backup/TLS/persistence.
- OCR end-to-end pada Docker dengan berkas sintetis.
- Database outage / upstream failure.
- Responsive mobile/tablet.
- Walkthrough panduan dan screenshot UI aktual.
- E2E UI penuh KRS/KPRS dan visual mandatory lock.

## Kesimpulan
Automated checks pada branch kerja lulus, tetapi QA belum lengkap untuk production penuh. PR #39 masih draft/open; tidak ada merge ke main atau deployment Render dan tidak ada perubahan database production.
