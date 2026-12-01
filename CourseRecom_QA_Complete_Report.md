# Laporan QA Lengkap CourseRecom

## Ringkasan eksekutif

Production Render dapat dibuka. Halaman login, aset utama, dan endpoint health berhasil diamati. Setelah implementasi penguncian MK wajib dan perbaikan fixture KPRS, backend **74 lulus, 0 gagal**; frontend **lint dan build lulus**. Parser juga berhasil membaca workbook admin yang diberikan sebagai 83 MK unik. Dari 10 skenario formulir, 7 dijalankan (7 lulus, 0 gagal) dan 3 tidak diuji. BUG-CR-001 dikoreksi sebagai kesalahan fixture/ekspektasi, bukan kegagalan validasi backend. Alur browser terautentikasi dan production tetap tidak diuji.

## Identitas, versi, dan lingkungan

- Aplikasi: CourseRecom, rekomendasi mata kuliah dari riwayat KHS.
- Production yang diamati: [https://courserecom-api.onrender.com](https://courserecom-api.onrender.com), 1 Desember 2026 (WIB).
- Source lokal: branch `codex/academic-rule-engine`, basis commit `7e62c48ae2757a8b42f8f4dbbfaa5aa96d315a11`, dengan perubahan lokal belum di-commit. Commit deployment Render tidak ditampilkan oleh aplikasi.
- Lingkungan browser: Windows, Google Chrome (versi OS/browser tidak terekspos); viewport teramati 1896 × 810 px.
- Backend uji: Python virtual environment repository; pytest menggunakan fixture SQLite temporer yang terisolasi, bukan database production. `pytest --basetemp` diarahkan ke workspace karena direktori pytest pada OS temp tidak dapat dibaca.
- Frontend: Node/npm dan dependency repository yang sudah tersedia; Vite 8.3.3.
- Waktu pencatatan: 1 Desember 2026, sekitar 13:35 WIB.
- Kelompok/kelas, penguji dan identitas pengembang: belum tersedia, tidak direkayasa.

## Arsitektur yang diaudit

- Frontend React 19 dan Vite 8, berada di `CourseRecomV2/frontend`.
- Backend FastAPI/Python dengan SQLAlchemy dan Alembic, berada di `CourseRecomV2/backend`.
- PostgreSQL untuk production; tes yang tersedia memakai SQLite.
- Root `Dockerfile` membangun frontend lalu menyertakan hasil `dist` di backend FastAPI; memasang Poppler dan Tesseract OCR.
- `render.yaml` memakai Docker, health check `/api/health`, `DATABASE_URL` eksternal, dan mematikan seed demo.
- `/api/health` hanya melaporkan status proses (`ok`), bukan konektivitas database.

## Fitur yang ditemukan pada source

- Autentikasi/akun: login, registrasi mahasiswa, sesi `/auth/me`, logout, profil.
- Mahasiswa: kurikulum, pratinjau/konfirmasi dan riwayat KHS, profil/minat, rekomendasi, draft/pengajuan rencana studi, KPRS, dokumen KRS resmi/verifikasi.
- Dosen PA: daftar bimbingan, daftar dan review rencana studi, KPRS.
- Admin Prodi: dashboard, roster/akun dan dosen, assignment dosen PA, katalog kelas/mata kuliah, impor data, evaluasi/pelatihan model, pengaturan, audit log dan laporan.
- Navigasi Tentang dan Panduan.
- Inventaris berdasarkan route di source saat ini; ini tidak membuktikan setiap halaman berhasil dijalankan di production.

## Hasil production Render

| Pemeriksaan | Hasil aktual |
|---|---|
| Halaman utama | Login CourseRecom termuat di URL production. |
| Aset | CSS `/assets/index-CjAD-4cA.css`, JS `/assets/index-i74s5KLv.js`, dan `logo.png` termuat; logo melaporkan lebar intrinsic 500 px. |
| Health | `GET /api/health` → HTTP berhasil, JSON `{"status":"ok","app":"CourseRecom"}`. |
| Login kosong | Setelah kedua field dikosongkan dan tombol Masuk ditekan, UI menampilkan “Username atau password salah.”; aplikasi tetap pada login. |
| Console | Pembacaan log browser tidak menunjukkan error JavaScript aplikasi pada observasi tersebut; log warning yang tampak berasal dari ekstensi browser, bukan origin CourseRecom. |
| CSS/JS/API komunikasi | Halaman utama dan health sama-origin terverifikasi. Alur terautentikasi tidak diuji; request API per role belum diamati. |
| Batas data | Tidak ada unggahan, registrasi, pengajuan, penghapusan, atau perubahan katalog pada production. |

Screenshot halaman login diambil dan ditampilkan pada sesi QA, tetapi antarmuka screenshot browser yang tersedia tidak memberikan file lokal untuk disimpan. Karena itu folder screenshots hanya disiapkan; tidak ada screenshot yang diklaim sebagai file bukti.

## Skenario pengujian (10)

| No | Skenario | Lingkungan dan observasi | Status |
|---:|---|---|---|
| 1 | Membuka dan menjalankan aplikasi | Production: login tampil, CSS/JS/logo terunduh, health mengembalikan `ok`. | Lulus |
| 2 | Alur utama KHS → rekomendasi → rencana studi | Tidak ada akun uji production; UI E2E setelah autentikasi tidak dijalankan. | Tidak Diuji |
| 3 | Data valid | Workflow backend yang tercakup (KHS, validasi/rekomendasi, KRS/admin) diproses dalam test fixture SQLite; test valid terkait lulus. | Lulus |
| 4 | Data kosong/tidak valid | Login production tanpa username/password mendapat notifikasi penolakan dan tetap di halaman login. | Lulus |
| 5 | Navigasi | Hanya tampilan anonim; navigasi dashboard setelah login tidak dapat diuji. | Tidak Diuji |
| 6 | Hak akses dan peran | Test RBAC dan ownership yang ada lulus lokal; tidak mencakup seluruh kombinasi endpoint dan tidak menguji akun production. | Lulus |
| 7 | Panduan pengguna | Halaman Panduan memerlukan login; isi tidak bisa dibandingkan secara manual. | Tidak Diuji |
| 8 | Rekomendasi dan aturan akademik | Test backend rekomendasi, prasyarat, nilai lulus dan validasi SKS yang tersedia lulus; hasil UI tidak diuji. | Lulus |
| 9 | Pengajuan KRS/KPRS dan review PA | Full pytest: valid KPRS mempertahankan MK wajib, penghilangan/penggantian wajib ditolak 422, kapasitas/cancel/review/audit diuji. | Lulus |
| 10 | Admin Prodi | Test endpoint/admin lulus lokal; parser katalog juga dipanggil langsung terhadap workbook admin dan memetakan 83 kode unik. Endpoint UI import dan perubahan database production tidak dijalankan. | Lulus |

**Rekap formulir:** 7 skenario dijalankan (7 lulus, 0 gagal), 3 tidak diuji. Status “lulus” untuk pengujian lokal merujuk hanya ke test backend yang tersedia, bukan E2E browser.

## Temuan bug / ketidaksesuaian

### BUG-CR-001 — fixture KPRS menghilangkan mata kuliah wajib

- Prioritas: sedang; status: **ditutup sebagai kesalahan fixture/ekspektasi test**.
- Reproduksi: `pytest tests/test_kprs_workflow.py::test_kprs_revalidates_reserves_capacity_and_releases_cancelled_seats -q`.
- Aktual: test membuat rencana studi berisi MK kategori `Wajib`, lalu mengirim KPRS penggantian dengan MK lain. Endpoint `POST /api/mahasiswa/kprs` mengembalikan `422` dan pesan “Mata kuliah wajib harus tetap ada di KRS”. Ekspektasi test adalah `201`.
- Sumber: validasi KRS di service akademik menolak penghapusan MK wajib; test KPRS mengharapkan penggantian diperbolehkan.
- Kepastian: spesifikasi akademik yang diberikan menyatakan MK wajib tidak boleh dihilangkan/diganti. 422 adalah perilaku yang benar. Fixture lama mengategorikan pengganti sebagai wajib dan hanya mengirim pengganti, sehingga ekspektasi 201 salah.
- Dampak: tidak ada cacat validasi backend yang terbukti. UI KPRS lama memakai input kode bebas dan tidak memaparkan penguncian kewajiban secara memadai; UI kini menunjukkan kewajiban terkunci dan hanya pilihan yang dapat diubah.
- Perbaikan/retest: rekomendasi sekarang memisahkan `mandatory_courses`, pilihan layak, dan penolakan; validator memerlukan semua MK wajib; endpoint KPRS mempertahankan MK wajib KRS approved. Fixture dibenahi menjadi MK wajib + pilihan awal + pilihan pengganti. Test negatif penghilangan/penggantian wajib menghasilkan 422; test validitas, kapasitas, pembatalan, review dan audit lulus. Full pytest: 74 passed.

## Hasil teknis

### Backend

- `python -m compileall -q app tests`: lulus (tidak ada sintaks gagal).
- `python -m pytest -q --basetemp=<workspace>/.qa_pytest_tmp`: **74 passed, 0 failed** (74 test, sekitar 25 detik; mencakup serialisasi flag wajib untuk KRS lama dan assertion audit KPRS).
- Test KPRS kini menguji penolakan hilangnya/penggantian MK wajib (422), perubahan pilihan valid (201), prasyarat stale, kursi/reservasi, pembatalan tanpa mengubah KRS approved, persetujuan PA dan audit trail.
- Tes lain termasuk RBAC/kepemilikan, parser dan workflow KHS, rekomendasi/validasi, KRS/KPRS, dosen/admin, database config, dan migrasi SQLite lulus pada run tersebut.
- Migrasi yang diuji adalah SQLite; PostgreSQL production tidak disentuh dan migrasi PostgreSQL nyata tidak dijalankan.
- Lima setup error pada run pertama berasal dari `PermissionError` saat pytest membaca `C:\Users\zax\AppData\Local\Temp\pytest-of-zax`. Run kedua mengalihkan basetemp ke workspace; suite selesai tanpa setup error.
- OCR Poppler/Tesseract dalam Docker tidak diuji end-to-end di image; unit parser saja tidak membuktikan OCR binary runtime.

### Frontend

- `npm run lint`: lulus tanpa diagnostic; `npm run build`: lulus (1.896 modul).
- Frontend sekarang menggabungkan MK wajib dari server ke draft, mengganti item tersimpan dengan versi server, mempertahankan MK wajib saat hapus massal, menampilkan status terkunci, dan menyusun KPRS dari MK wajib terkunci serta pilihan. Serializer KRS memberi flag kanonis pada data lama.
- Parser katalog menerima header workbook admin (`SEMESTER 1`, `Kode_MK`, `Nama_MK`, `Jenis_MK`, `Bobot_MK`, `Prasyarat_MK`) dan kolom keterangan terakhir tanpa nama; pembacaan langsung menghasilkan 83 kode unik dan menggabungkan semester berulang.

### Browser dan deployment

- Browser production digunakan untuk halaman anonim dan health endpoint saja; tidak ada E2E role-authenticated.
- Responsif 1366×768, 768×1024, dan 390×844 tidak diuji. Tidak ada viewport override atau screenshot bukti tersimpan.
- Konfigurasi `render.yaml` dan Dockerfile dibaca, tetapi deployment tidak dibangun ulang dan commit Render tidak diketahui.
- Production database PostgreSQL, TLS/provider, dan koneksi pasca-startup tidak divalidasi.

## Penilaian pengalaman pengguna

- Aplikasi mudah dibuka: **Baik** — login dan health dapat diakses.
- Menu/navigasi: **belum dinilai** — dashboard autentikasi tidak tersedia.
- Instruksi/pesan: **Cukup** — respons kosong generik jelas menolak login, tetapi pesan dan alur lainnya belum dicoba.
- Proses utama: **belum dinilai** — tidak ada akses role production.
- Tampilan konsisten/terbaca: **Baik** pada halaman login yang diamati.
- Panduan sesuai aplikasi: **belum dinilai** — halaman butuh login.

## Tindak lanjut dan retest

1. Jalankan browser E2E terautentikasi untuk mahasiswa/dosen/admin dan viewport desktop/tablet/mobile.
2. Jalankan migrasi dan integrasi PostgreSQL di staging yang terisolasi.
3. Buktikan OCR Poppler/Tesseract dalam image Docker.
4. Jangan deploy/merge tanpa workflow persetujuan tersendiri; data production tidak diubah.

## Kesimpulan kesiapan

Aturan wajib dan KPRS telah diperbaiki dan diuji lokal; BUG-CR-001 ditutup sebagai fixture test yang salah. Frontend lolos lint/build dan backend 74/74. Ini belum menjadi bukti kesiapan E2E penuh: pengujian role production, browser automation, PostgreSQL staging, OCR Docker, dan layout responsif masih belum dijalankan. Tidak ada data production atau deployment yang diubah.
