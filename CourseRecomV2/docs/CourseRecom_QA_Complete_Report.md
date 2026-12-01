# CourseRecom — QA Complete Report

**Tanggal QA lanjutan:** 1 Desember 2026  
**Production:** https://courserecom-api.onrender.com/  
**Repository:** https://github.com/munggar/CourseRecom  
**Branch pemeriksaan:** `fix/mandatory-krs-kprs-20261201`  
**Commit CI yang lulus:** `cd2b5d1b3a65c48ae8b7f49694cf2fa5b7894980`  
**Pull request:** [#39 — Enforce locked mandatory courses in KRS/KPRS and separate ML recommendations](https://github.com/munggar/CourseRecom/pull/39)  
**GitHub Actions:** [Run 46599220861](https://github.com/munggar/CourseRecom/actions/runs/46599220861)

## 1. Ringkasan eksekutif

Perubahan aturan akademik dan pengujian regresi telah diperiksa pada branch kerja. Hasil CI untuk commit tersebut:

| Pemeriksaan | Hasil |
|---|---|
| Backend pytest | **124 passed, 22 warnings** dalam 51,68 detik |
| Frontend lint | **Lulus** |
| Frontend production build | **Lulus** |
| Browser E2E smoke (Playwright Chromium) | **Lulus** |
| Submission package validation | **Lulus** |
| GitHub Actions | **4 dari 4 job lulus** |

Hasil ini membuktikan automated backend tests, frontend lint/build, browser smoke journey lokal, dan validasi paket submission pada branch tersebut. Hasil ini **tidak** membuktikan seluruh alur setelah login pada Render, integrasi PostgreSQL production, OCR end-to-end, seluruh halaman UI, atau responsive mobile/tablet.

QA awal yang dilaporkan sebelumnya menyatakan halaman Render, aset frontend, dan `/api/health` dapat diakses. Pemeriksaan itu tidak sama dengan pengujian alur bisnis setelah login di production.

**Kesimpulan kesiapan:** perlu pemeriksaan lanjutan sebelum merge/deploy atau klaim siap produksi penuh. Tidak ada merge ke `main`, perubahan database production, maupun deployment Render pada pekerjaan ini.

## 2. Aturan akademik yang diterapkan

Keputusan akademik:

- Mata kuliah wajib semester target harus diambil, tidak boleh dihapus atau diganti.
- Mata kuliah wajib masuk otomatis ke Draft KRS dan ditandai terkunci.
- Mata kuliah wajib tidak ditampilkan sebagai kartu rekomendasi.
- Daftar rekomendasi hanya berisi mata kuliah nonwajib yang lolos aturan akademik dan dinilai oleh hybrid recommender yang sudah ada.
- KPRS hanya mengubah mata kuliah nonwajib; seluruh mata kuliah wajib dari KRS approved harus dipertahankan.
- HTTP 422 saat KPRS menghilangkan mata kuliah wajib adalah penolakan yang benar, bukan kegagalan validasi yang harus dilonggarkan.

Mesin rekomendasi tetap menggunakan implementasi hybrid existing: sinyal collaborative/kemiripan histori mahasiswa dan content-based scoring. Jika cohort kolaboratif tidak memadai, fallback content-based yang ada tetap digunakan. Tidak dibuat skor statis.

## 3. Perubahan implementasi pada branch kerja

| Area | Perubahan |
|---|---|
| `recommendation.py` | Classifier mata kuliah wajib digunakan untuk ORM Course dan data terserialisasi. Bucket wajib dipisah dari rekomendasi dan kandidat nonwajib yang ditolak. |
| `academic.py` | Validasi KRS mewajibkan seluruh mata kuliah wajib semester target dan menolak pengajuan jika wajib tersebut memiliki kondisi akademik yang terblokir. |
| `mahasiswa.py` | Endpoint KPRS memeriksa wajib dari KRS approved dan daftar wajib saat ini; penghilangan wajib ditolak. |
| `dosen.py` | Review Dosen PA menggunakan classifier yang sama dan memeriksa agar wajib tidak dihilangkan saat approval KPRS. |
| `App.jsx` | Kartu wajib di bagian rekomendasi dihapus; draft menormalisasi dan menambahkan item wajib otomatis; KPRS menampilkan wajib terkunci dan menggabungkannya ke payload. |
| Backend tests | Fixture KRS dipisahkan antara `mandatory_courses` dan `recommendations`; ditambahkan test untuk wajib yang terblokir. |
| KPRS workflow test | Fixture mencakup mata kuliah wajib + pilihan; omission wajib harus 422, sementara penggantian pilihan dengan wajib tetap dipertahankan harus berhasil jika syarat lain valid. |
| Aksesibilitas | Input Angkatan diberi `aria-label` stabil setelah browser smoke test menemukan selector lama tidak cocok. |

Dokumentasi aturan: [ATURAN_AKADEMIK_KRS_KPRS.md](ATURAN_AKADEMIK_KRS_KPRS.md).

## 4. Sepuluh skenario dalam formulir

| No. | Skenario | Status | Bukti / batasan |
|---:|---|---|---|
| 1 | Membuka / menjalankan aplikasi | **Lulus** | QA awal melaporkan halaman, aset, dan health production tersedia; browser smoke lokal juga lulus. Ini bukan bukti alur production setelah login. |
| 2 | Alur utama mahasiswa sampai persetujuan KRS | **Tidak diuji** | Browser CI melakukan login mahasiswa dan membuka Upload KHS, tetapi tidak menjalankan alur lengkap KHS → rekomendasi → draft → submit → review Dosen PA di production. |
| 3 | Memasukkan data valid | **Lulus** | Test backend dan browser smoke registrasi/import roster dengan data sintetis lulus. |
| 4 | Memasukkan data tidak valid/kosong | **Lulus** | Test validasi backend lulus; KPRS yang menghilangkan wajib ditolak dengan 422 sesuai aturan. |
| 5 | Navigasi antarhalaman/menu | **Lulus** | Browser smoke: login Admin, Kelas & Jadwal, download template, impor roster; login mahasiswa dan membuka Upload KHS; registrasi manual dan login kembali. Cakupannya terbatas pada smoke journey. |
| 6 | Hak akses/peran pengguna | **Lulus** | Backend RBAC/ownership tests lulus; smoke browser memeriksa sesi Admin dan Mahasiswa. Seluruh kombinasi role pada production belum diuji. |
| 7 | Kesesuaian panduan pengguna | **Tidak diuji** | Dokumentasi/source diperiksa secara statis; belum ada walkthrough pengguna yang teramati untuk setiap role. |
| 8 | Rekomendasi ML dan mata kuliah wajib | **Lulus (backend/build)** | Suite backend lulus; pemisahan classifier/validasi diperbarui; frontend lint/build lulus. Tampilan rekomendasi/draft terkunci belum diuji visual melalui E2E khusus. |
| 9 | KRS, KPRS, dan review Dosen PA | **Lulus (backend integration)** | Workflow TestClient memeriksa omission wajib (422), payload valid (201), validasi ulang prasyarat, reservasi kapasitas, pembatalan, persetujuan PA, dan audit trail. Bukan UI production. |
| 10 | Pengelolaan data Admin Prodi | **Lulus (API/browser smoke)** | Backend test suite lulus; browser smoke impor roster, ekspor kredensial, serta download template lulus. Visual seluruh CRUD katalog production belum diuji. |

**Rekap formulir:** 8 lulus, 0 gagal, 2 tidak diuji. Dua skenario tidak diuji adalah alur utama penuh pada production dan walkthrough kesesuaian panduan oleh pengguna.

## 5. Temuan dan perbaikan

### BUG-CR-001 — ketidaksesuaian fixture/ekspektasi test KPRS

**Klasifikasi akhir:** kesalahan fixture/ekspektasi test, bukan bug validasi backend.

Test lama mengirim hanya kode mata kuliah pengganti dan tidak menyertakan mata kuliah wajib dari KRS approved. Menurut aturan akademik yang sudah ditetapkan, penghilangan itu memang harus ditolak dengan HTTP 422. Test diubah agar payload valid mempertahankan wajib; test negatif tetap memastikan omission wajib ditolak. CI terbaru: 124 passed.

### BUG-CR-002 — selector aksesibilitas input Angkatan

Browser smoke semula mencari input sebagai spinbutton dengan accessible name tepat “Angkatan”, tetapi input tidak memiliki nama yang stabil karena label turut memuat petunjuk. Ditambahkan `aria-label="Angkatan"`. Browser smoke terbaru lulus.

### BUG-CR-003 — mata kuliah wajib tampil di bagian rekomendasi

Kartu mata kuliah wajib di bagian rekomendasi dihapus. Mata kuliah wajib dipertahankan sebagai item otomatis/terkunci pada Draft KRS. Build/lint lulus, tetapi tampilan halaman rekomendasi dan draft belum diuji visual melalui E2E yang membuka data KHS mahasiswa. Temuan ini masih menunggu retest visual.

## 6. Hasil teknis terperinci

### Backend

- Perintah CI: `python -m pytest -q`.
- Hasil: **124 passed, 22 warnings, 51.68 seconds**.
- Warning tidak menggagalkan suite; mencakup deprecation dependency/framework dan SQLAlchemy warning pada test cleanup.
- Suite dijalankan pada GitHub Actions dengan database SQLite testing, bukan PostgreSQL production.

### Frontend

- `npm run lint`: lulus.
- `npm run build`: lulus.
- Hasil ini memvalidasi lint dan production bundle, bukan seluruh interaksi visual/browser.

### Browser E2E

Browser Playwright Chromium berjalan terhadap frontend/backend lokal dan SQLite sementara di CI. Smoke journey yang lulus:

1. Login Admin Prodi.
2. Memeriksa sesi cookie HttpOnly, SameSite Lax, dan tidak menyimpan JWT di localStorage.
3. Membuka Kelas & Jadwal dan mengunduh template Excel.
4. Mengimpor satu baris roster sintetis, membuat akun, dan mengunduh kredensial awal.
5. Logout dan memastikan cookie sesi dibersihkan.
6. Login sebagai mahasiswa hasil impor dan membuka halaman Upload KHS.
7. Registrasi manual mahasiswa kedua tanpa kode registrasi dan login.
8. Tidak ada page error JavaScript pada journey tersebut.

Smoke ini bukan pengujian semua menu, alur KRS/KPRS melalui UI, atau login production.

### Submission package

Job validasi paket submission pada workflow juga lulus.

## 7. Hal yang masih belum diverifikasi

- Login akun uji production dan seluruh navigasi setelah login di Render.
- Alur browser penuh mahasiswa dari KHS sampai pengajuan dan review KRS/KPRS.
- Visualisasi halaman rekomendasi ML dan penanda locked pada Draft KRS melalui browser.
- PostgreSQL nyata: koneksi, migrasi, backup/restore, TLS, dan persistence.
- OCR end-to-end dalam Docker image dengan PDF scan dan gambar sintetis.
- Database outage, API upstream timeout/failure, dan recovery.
- Responsive layout desktop/tablet/mobile dengan browser nyata.
- Walkthrough panduan bersama pengguna.
- Screenshot UI aktual. Browser smoke CI lulus, tetapi file screenshot tidak dihasilkan/tersimpan pada folder bukti.

## 8. Kesimpulan dan rekomendasi

Perubahan aturan wajib/KPRS telah lulus automated backend tests, frontend lint/build, dan browser smoke CI pada branch kerja. Namun, cakupan QA keseluruhan belum lengkap karena beberapa pemeriksaan production, PostgreSQL, OCR, responsive, visual rekomendasi, dan E2E KRS/KPRS masih belum dilakukan.

Rekomendasi:
1. Lakukan browser E2E lengkap dengan data dan akun sintetis pada staging/lingkungan uji yang menggunakan PostgreSQL.
2. Verifikasi UI bahwa mata kuliah wajib otomatis masuk, terkunci, tidak muncul sebagai rekomendasi, dan SKS-nya dihitung.
3. Uji OCR end-to-end, database outage/recovery, serta migrasi/backup PostgreSQL pada environment terisolasi.
4. Uji responsive desktop/tablet/mobile dan lakukan walkthrough panduan pengguna.
5. Setelah seluruh retest dan review visual selesai, baru pertimbangkan merge dan deployment.

**Batas aman:** PR #39 masih draft/open, branch terpisah dari `main`. Tidak ada perubahan database production, merge ke `main`, atau deployment Render. Laporan ini tidak menyatakan aplikasi bebas dari seluruh bug.
