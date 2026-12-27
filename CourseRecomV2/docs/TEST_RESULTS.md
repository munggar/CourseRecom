# Hasil uji lokal CourseRecom · 22 Desember 2026

Nomor di bawah mengikuti dua tabel uji silang. Kolom bukti merujuk ke pemeriksaan yang dijalankan di komputer lokal. Angka dalam laporan versi lama merujuk ke tanggal dan kode saat laporan itu dibuat.

## Ringkasan

| Pemeriksaan | Hasil lokal |
|---|---|
| Backend, eksekusi pertama | 147 lulus, 0 gagal, 24 peringatan, 181,56 detik |
| Backend, eksekusi kedua | 147 lulus, 0 gagal, 24 peringatan, 175,56 detik |
| Frontend | 5 lulus, 0 gagal, build berhasil, lint 0 kesalahan dan 5 peringatan React |
| Browser | Dua alur lulus dengan katalog bawaan dan dengan Excel Admin |
| Migrasi pada salinan database | Versi `20261105_02` ke `20261222_10`. Seluruh 83 kode STI aktif. Salinan lama memiliki 7 akun dan belum memiliki nilai, KHS atau rencana studi. Jumlah baris tersebut tetap sama. |

## Kurikulum STI semester 1–8

Angka berikut mengikuti 83 kode unik dari Excel Admin. Satu mata kuliah pengayaan dapat tersedia di beberapa semester. Entri tambahan yang tersimpan di database di luar Excel tidak masuk hitungan tabel.

| Semester | Mata kuliah ditawarkan | Mata kuliah berlabel wajib | SKS wajib |
|---|---:|---:|---:|
| 1 | 8 | 8 | 18 |
| 2 | 9 | 9 | 19 |
| 3 | 29 | 9 | 19 |
| 4 | 9 | 9 | 21 |
| 5 | 28 | 8 | 17 |
| 6 | 9 | 5 | 9 |
| 7 | 30 | 5 | 14 |
| 8 | 1 | 0 | 0 |

Skripsi semester 8 bernilai 6 SKS dan dikategorikan sebagai tugas akhir bersyarat di Excel. [Tes progresi semester](../backend/tests/test_sti_curriculum.py) memeriksa KRS pertama, daftar wajib, pilihan, batas SKS Praktik Kerja, syarat Skripsi serta hak Admin untuk memverifikasi atau mencabut kelulusan ujian proposal. Dua prasyarat tanpa kode yang cocok tercantum di [README](../README.md) dan masih perlu pemeriksaan PA.

## Lingkungan dan batas pengujian

- Windows, Python 3.14, FastAPI 0.162.0, SQLite sementara, Node.js 24 dan Edge headless melalui Playwright. Tes browser memakai zona waktu UTC untuk memeriksa tampilan WIB.
- KHS berupa PDF teks sintetis dengan empat semester. Daftar mata kuliah diuji dengan jadwal hasil migrasi dan berkas `DATA MK UNTUK-ADMIN COURSE RECOM.xlsx` dari ruang kerja. Delapan kode yang diperiksa pada draf dan PDF adalah `03045008`, `03045016`, `03045050`, `03045051`, `03045052`, `03045053`, `03045097` dan `03045104`.
- Pengujian keamanan memakai konfigurasi produksi pada aplikasi lokal dan simulasi HTTPS melalui proksi. Server publik, PostgreSQL, API identitas kampus dan OCR dokumen pindai asli tidak diuji. Pembatas percobaan berjalan per proses aplikasi.

## Hasil menurut skenario

| No. | Hasil | Bukti dan perilaku yang diperiksa |
|---|---|---|
| 01 | PASS | Halaman masuk pada lebar 390 dan 1.366 piksel tidak meluap secara horizontal. |
| 02 | PASS | KHS empat semester menghasilkan enam mata kuliah inti dan dua Bahasa Jepang. Browser memeriksa 8 wajib, 17 SKS, pilihan kelas, pengajuan, persetujuan PA dan isi PDF. |
| 03 | PASS | Dashboard mengikuti peran. Pratinjau belum mengubah riwayat sampai konfirmasi KHS. |
| 04 | PASS | Lima login salah menghasilkan 401, lalu permintaan keenam mendapat 429 dengan waktu tunggu positif. Reset oleh Admin memiliki penghitung sendiri. |
| 05 | PASS | Setiap menu samping Admin, mahasiswa dan PA membuka halaman dengan isi dan penanda aktif. |
| 06 | PASS | Akses lintas peran yang diuji mendapat 403. Jalur dokumentasi produksi dan OpenAPI mendapat 404. |
| 07 | PASS | Peninjauan panduan aktif menunjukkan nilai D lulus secara bawaan, dua peminatan STI konsisten dan hasil tes dibedakan menurut versi. |
| 08 | PASS | Respons HTTPS lokal memuat CSP, HSTS, X-Frame-Options dan X-Content-Type-Options. |
| 09 | PASS | Registrasi publik mendapat 410. Login produksi memerlukan roster resmi aktif terverifikasi. NIM duplikat dalam berkas ditolak. |
| 10 | PASS | Formulir menyebut NIM, NIP, username dan email. Tampilkan atau sembunyikan password serta pemulihan dengan password sementara berhasil. |
| 11 | PASS | Dua eksekusi pytest pada basis data terpisah lulus seluruhnya. |
| 12 | PASS | Waktu pengajuan PA berasal dari peristiwa kirim terakhir. Pukul 16.49 UTC tampil 23.49 WIB. |
| 13 | PASS | Prasyarat TI201 yang belum dipenuhi menghasilkan penolakan. |
| 14 | PASS | Pada batas 22 SKS, 18 diterima dan 24 ditolak. |
| 15 | PASS | IPK 2,99, 3,34 dan 3,35 menghasilkan kuota 20, 22 dan 24 SKS. |
| 16 | PASS | Jadwal 08–10 berbenturan dengan 09–11 dan tidak berbenturan dengan 10–12. |
| 17 | PASS | Kecerdasan Bisnis diterima untuk STI dan ditolak untuk Teknik Mesin. |
| 18 | PASS | Nilai terakhir pada mata kuliah ulang menghasilkan IPK 1,2 pada data uji. |
| 19 | PASS | SKS lulus tidak dihitung dua kali setelah pengulangan. Total data uji 5 SKS. |
| 20 | PASS | Validasi menolak penghapusan mata kuliah wajib, termasuk dalam koreksi Admin. |
| 21 | PASS | Hanya satu dari dua transaksi serentak mendapatkan kursi terakhir di SQLite. |
| 22 | PASS | Pembatalan KPRS yang menunggu keputusan melepaskan kursi tambahan. |
| 23 | PASS | Mahasiswa pembanding dibatasi ke akun aktif dari prodi yang sama. |
| 24 | PASS | Bobot efektif 62,5% dan 37,5% menghasilkan skor 87,5. |
| 25 | PASS | Label lama Manajemen Teknologi Informasi dipetakan ke Manajemen Sistem Informasi. |
| 26 | PASS | Pukul 00.00 UTC ditampilkan sebagai 07.00 WIB. Perpindahan tanggal juga diperiksa. |
| 27 | PASS | Setelah lima kegagalan, HTTP 429 menyertakan `Retry-After` positif. |
| 28 | PASS | Label Wajib Semester 5 hanya mengunci semester 5 pada data uji semester 5 dan 6. |
| 29 | PASS | Baris dengan nomor urut dan pemisah vertikal mempertahankan kode 03045018, 2 SKS, A. |
| 30 | PASS | Baris tanpa nomor urut menghasilkan kode, SKS dan nilai yang sama, termasuk ketika ada kolom nilai angka. |

## Lokasi bukti pengujian

- [Alur tiga peran dan PDF](../e2e/run_browser_smoke.py), [akses API dan waktu pengajuan](../backend/tests/test_api_rbac.py), [roster dan pembatas login](../backend/tests/test_student_roster.py).
- [Katalog](../backend/tests/test_course_catalog.py), [migrasi](../backend/tests/test_migrations.py), [pembacaan KHS](../backend/tests/test_khs_parser.py) dan [konfirmasi KHS](../backend/tests/test_khs_workflow.py).
- [Aturan akademik](../backend/tests/test_validation.py), [IPK, SKS dan kursi](../backend/tests/test_academic.py), [KPRS](../backend/tests/test_kprs_workflow.py) serta [skor rekomendasi](../backend/tests/test_recommendation_scoring.py).
- [Tampilan waktu dan peminatan](../frontend/src/utils/formatDateTime.test.js), [perhitungan IPK dan kewajiban semester](../frontend/src/utils/academic.test.js) dan [isi panduan aplikasi](../frontend/src/data/guideSections.js).

## Cara menjalankan ulang

Dari folder `CourseRecomV2`, gunakan Python dengan pustaka backend dan Playwright terpasang, serta dependensi npm frontend. Jalankan tes backend dua kali pada proses terpisah.

```powershell
Set-Location backend
python -m pytest -q
python -m pytest -q
Set-Location ../frontend
npm test
npm run lint
npm run build
Set-Location ..
$env:BROWSER_CHANNEL = 'msedge'
$env:E2E_PREVIEW = '1'
python e2e/run_browser_smoke.py
$env:COURSE_CATALOG = (Resolve-Path '../DATA MK UNTUK-ADMIN COURSE RECOM.xlsx').Path
python e2e/run_browser_smoke.py
```

Pengujian browser pertama menggunakan katalog hasil migrasi. Pengujian kedua memerlukan berkas Excel Admin di folder induk. Kedua pengujian memulai server sementara di port 8000 dan 5173.

## Revisi final lokal 27 Desember 2026

- Backend `python -m pytest -q` setelah rebase ke `origin/main` `87be8e7`: **154 passed**, 24 warnings (DeprecationWarning dan SQLAlchemy SAWarning), 0 failed.
- Frontend `npm test -- --run`: **8 passed**.
- Frontend lint: **0 errors**, 5 React warnings. Build Vite production: **passed**.
- Playwright browser smoke: **passed** pada SQLite lokal terisolasi dan data sintetis. Alur mencakup KHS sampai KRS disetujui PA dan PDF resmi; lihat `revisions/E2E_AUTOMATED_REPORT.md` untuk batas cakupan.
- Screenshot: 18 gambar dari aplikasi berjalan beserta manifest tersimpan pada `revisions/evidence/screenshots/`.
- UAT manusia, PostgreSQL production, backup/restore, dan seluruh alur KPRS tidak dinyatakan lulus oleh hasil otomatis ini.

## Arsip hasil 7 Desember 2026

Catatan berikut berlaku untuk cabang lama yang masih menyediakan pendaftaran mandiri. Ikuti [panduan akun aktif](ONBOARDING_FLOW.md) untuk versi sekarang.

<details>
<summary>Hasil historis pada cabang fix/dual-onboarding-security-and-qa</summary>

- Backend `pytest`: **135 passed** (72.41 s). Includes fresh/legacy migration tests and the new grade/course/reset limiter regressions. Retest used a project-local `--basetemp` after Windows denied access to pytest's shared temporary directory.
- Frontend unit tests: **3 passed**.
- Frontend production build: **passed**.
- Frontend lint: **passed with four existing React warnings** (3 `set-state-in-effect`, 1 `preserve-manual-memoization`).
- Playwright Chromium E2E: **passed** for Admin regular import, re-import without credential rotation, eligibility-only import, lanjut studi registration/login, password reset, and student dashboard/KHS entry.
- Submission ZIP builder: **passed**, 130 files packaged; validation found no `.vscode`, database, actual environment secrets, or `DATA MK UNTUK-ADMIN COURSE RECOM.xlsx` entries.
- Python compile check: **passed**.
- Push: branch commit was confirmed on `origin/fix/dual-onboarding-security-and-qa`.
- GitHub Actions: no run exists for this feature branch. The workflow runs on PRs targeting `main` and pushes to `main`; no PR was opened because `gh auth status` returned HTTP 401 for the configured account.

The onboarding regression tests cover:

- Regular Admin import, one-time credentials and safe re-import.
- Eligibility-only import with no account creation.
- Successful no-invitation self-registration and login.
- Duplicate registration, unknown NIM and mismatched name rejection.
- Identity-matched legacy account linking without password rotation; mismatches stop the import.

The existing Python suite also covers the recommendation, KHS, KRS/KPRS, account security, timestamp and authorization regressions documented in the improvement report.

### Cakupan pada versi lama

The browser E2E covers both onboarding routes and related account handling. Academic backend integration tests cover KHS confirmation, recommendations, server-side draft, advisor review, KRS and KPRS. The Playwright flow does not yet automate the entire KHS-to-official-KRS-to-KPRS journey in one browser scenario. Hosted PostgreSQL, production proxy, external SSO, and a campus identity API are not exercised.

No test result is described as passing unless it is recorded from the final local run. GitHub Actions status is reported separately after push if GitHub authentication permits it.

</details>
