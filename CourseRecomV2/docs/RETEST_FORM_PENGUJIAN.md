# Retest Form Pengujian CourseRecom

Tanggal pemeriksaan: 7 Desember 2026
Sumber baseline: `Form-Pengujian-CourseRecom-Lengkap.pdf` (11 halaman).
Versi kode: branch `fix/dual-onboarding-security-and-qa` dengan perubahan lokal yang tercatat pada laporan ini.

## Hasil temuan utama

| ID formulir | Hasil retest | Bukti / catatan |
|---|---|---|
| BUG-01 — percobaan login berulang | Ditutup | Rate limit login diuji; reset password Admin kini memakai cooldown yang sama. Regresi reset berulang mengharapkan HTTP 429 setelah batas konfigurasi. |
| BUG-02 — pendaftaran mahasiswa tanpa verifikasi roster | Ditutup | Pendaftaran akun mandiri dinonaktifkan (HTTP 410); seluruh akun dibuat Admin melalui roster dan akun lama yang cocok ditautkan tanpa mengganti password. |
| BUG-03 — dokumentasi API tampil di produksi | Ditutup | FastAPI menonaktifkan `/docs`, `/redoc`, dan OpenAPI pada environment production. |
| BUG-04 — header keamanan hilang | Ditutup | Header CSP, HSTS pada HTTPS production, X-Frame-Options, nosniff, Referrer-Policy, dan Permissions-Policy diterapkan; tes header API lulus. |
| BUG-05 — grade D diperlakukan tidak konsisten | Ditutup | Passing-grade berasal dari konfigurasi; tes rekomendasi dan progres akademik masuk dalam suite lulus. |
| BUG-06 — identitas login dan sesi tidak konsisten | Ditutup pada cakupan tes | Login, rotasi versi token, reset password, dan invalidasi sesi lama diuji. Tidak ada kegagalan pada suite lokal. |
| BUG-07 — label dan alur autentikasi membingungkan | Diperbaiki | Label login diperjelas, password dapat ditampilkan, teks utama login dilokalkan, dan peminatan pendaftaran memakai katalog server. |
| BUG-08 — enam MK wajib semester 5 tidak muncul | Ditutup | Regresi menguji enam nama dari workbook: Kemuhammadiyahan, Pengembangan Sistem Informasi Manajemen, Mobile Application, Praktikum Mobile Application, Perancangan Infrastruktur Teknologi Informasi, serta Manajemen Proyek dan Perubahan. |
| BUG-09 — tes backend gagal | Ditutup untuk versi yang diuji | `pytest` penuh: 135 passed. Percobaan pertama terhalang hak akses direktori temporer pytest Windows; pengulangan memakai direktori lokal proyek lulus. |
| BUG-10 — waktu KRS bergeser tujuh jam | Ditutup pada cakupan tes | Utilitas waktu WIB dan alur KRS tercakup pada tes backend/frontend yang lulus. |
| BUG-11 — footer mencantumkan grup yang salah | Ditutup | Browser E2E memeriksa footer dan menemukan `Kelompok 2`. |

## Temuan tambahan dan cakupan yang tersisa

| ID formulir | Hasil retest | Catatan |
|---|---|---|
| NEW-01 — CORS terlalu luas | Ditutup | Production memakai daftar origin eksplisit; regex localhost hanya aktif di development. |
| NEW-02 — helper Gemini tidak terpakai / model lama | Sebagian ditutup | Default model konfigurasi diperbarui dan API key tetap dikirim melalui header. Helper masih belum dipanggil oleh rute rekomendasi; teks rekomendasi yang tampil dibuat lokal. Tidak ada data KHS yang dikirim ke Gemini dalam alur saat ini. |
| NEW-03 — berkas lokal ikut paket distribusi | Lulus pemeriksaan paket sebelumnya | Hasil paket sebelumnya mencatat 130 berkas dan tidak memasukkan `.vscode`, database, secret environment, atau workbook admin. Paket tidak dibangun ulang pada retest ini. |
| NEW-04 — dokumentasi ganda / klaim lama | Perlu perawatan | Laporan historis tetap disimpan. Dokumen ini menjadi retest berdasarkan formulir; laporan lama tidak boleh dipakai sebagai status terkini tanpa membaca tanggal dan konteksnya. |
| NEW-05 — frontend monolitik | Belum ditangani | `frontend/src/App.jsx` masih besar. Risiko perubahan dan pemeliharaan tetap ada, tetapi bukan kegagalan fungsional yang dapat ditutup oleh tes regresi ini. |
| NEW-06 — cakupan tes frontend tipis | Diperbaiki sebagian | 3 tes unit utility dan browser E2E lulus. E2E belum mengotomasi satu perjalanan penuh KHS sampai KRS resmi dan KPRS dalam satu browser. |
| NEW-07 — berkas rute backend besar | Belum ditangani | Dekomposisi modul adalah pekerjaan arsitektur tersendiri dan tetap menjadi utang teknis. |
| NEW-08 — klaim model hybrid tanpa peer | Ditutup pada UI | Label umum tidak lagi menyatakan hybrid pada semua keadaan; panel membedakan collaborative-plus-content dan content-based fallback menurut mode yang dikembalikan API. |
| NEW-09 — pilihan program/peminatan statis | Ditutup pada alur pendaftaran | Form pendaftaran membaca program/minat dari `/auth/program-interests`; pilihan STI tetap mengikuti dua peminatan resmi yang dikonfigurasi. |
| NEW-10 — parser kode MK angka | Lulus tes parser | Impor katalog Excel memiliki tes untuk kolom Bahasa Indonesia, prasyarat, dan kode/semester berulang. |
| NEW-11 — draft KRS hanya di localStorage | Ditutup pada penyimpanan utama | Draft tersimpan melalui API dan database. Browser masih memakai localStorage berlingkup NIM sebagai pemulihan lokal; UI sekarang menampilkan status menyimpan/tersimpan/gagal dan meter kuota SKS. Tes browser belum menguji putus koneksi saat autosave. |

## Perubahan alur akun setelah retest awal

- Pendaftaran akun mandiri dihapus; endpoint lama mengembalikan HTTP 410.
- Seluruh akun mahasiswa baru dibuat Admin dengan password awal bersama `uhamka123`.
- Modal saran ganti password bersifat opsional dan dapat ditutup dengan **Nanti**.
- Pemulihan password menerima password lama atau password sementara dari Admin, lalu mencabut sesi lama setelah password baru disimpan.

## Verifikasi lokal

- Backend: `python -m pytest -q --basetemp=.pytest-temp-retest-20261207-a` — **135 passed**.
- Frontend: `npm test` — **3 passed**.
- Frontend: `npm run lint` — **lulus dengan 4 peringatan React yang telah ada** (3 `set-state-in-effect`, 1 `preserve-manual-memoization`).
- Frontend: `npm run build` — **lulus**.
- Browser: `python e2e/run_browser_smoke.py` — **lulus**.
- GitHub Actions dan environment production tidak diperiksa pada retest lokal ini.

## Kesimpulan

Temuan fungsional dan keamanan utama dalam sampel formulir tertutup pada cakupan regresi lokal. Ini tidak membuktikan aplikasi bebas dari seluruh bug: helper Gemini yang tidak terhubung, struktur file yang besar, perjalanan akademik end-to-end di browser, deployment production, dan kondisi operasional kampus masih di luar cakupan atau merupakan pekerjaan tersisa.
