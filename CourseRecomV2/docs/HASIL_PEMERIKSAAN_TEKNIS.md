# Hasil Pemeriksaan Teknis CourseRecom

> **Pembaruan terbaru — 1 Desember 2026:** ringkasan pemeriksaan 10 November di bawah adalah riwayat pemeriksaan awal. Hasil retest terbaru pada branch `fix/mandatory-krs-kprs-20261201`, commit `cd2b5d1b3a65c48ae8b7f49694cf2fa5b7894980`, adalah **124 pytest passed, 22 warnings; frontend lint/build lulus; Playwright browser smoke lulus; submission package lulus**. Keempat job CI pada [run 46599220861](https://github.com/munggar/CourseRecom/actions/runs/46599220861) berhasil. Hasil CI ini menggunakan SQLite testing dan aplikasi lokal, bukan PostgreSQL atau browser production.


**Tanggal pemeriksaan:** 10 November 2026  
**Cakupan:** endpoint dan akses peran, database, dokumen, OCR, Gemini, startup, persistence, serta tes backend.

## Ringkasan

| Area | Hasil | Catatan utama |
|---|---|---|
| Endpoint API dan role access control | Terpasang; pemeriksaan statis selesai | Semua route admin dibatasi untuk admin; route dosen dan mahasiswa memakai guard peran. Tes tidak menguji setiap kombinasi route/peran. |
| PostgreSQL dan kompatibilitas koneksi | Konfigurasi tersedia; koneksi nyata belum diverifikasi | Driver psycopg tersedia dan URL PostgreSQL dinormalisasi. Docker daemon tidak tersedia; tes migrasi menggunakan SQLite. |
| Penyimpanan PDF, KHS, dan KRS resmi | Tersimpan di database | Konten disimpan sebagai BLOB; bukan di filesystem atau object storage. |
| Poppler dan Tesseract | Ada pada image backend Docker | Binary tersebut tidak ditemukan pada host lokal yang diperiksa, sehingga OCR scan belum dapat dijalankan langsung dari host. |
| Gemini | Opsional | Tanpa API key, penjelasan menggunakan fallback lokal. |
| Startup dan health check | Migrasi/seed berjalan saat startup; health endpoint tersedia | `/api/health` tidak memeriksa koneksi database setelah aplikasi berjalan. |
| Persistence container | Disiapkan | Compose lokal menggunakan volume PostgreSQL; deployment cloud mengandalkan database eksternal yang persisten. |
| Tes alur dan migrasi | **72 lulus, 1 gagal** | Kegagalan pada tes workflow KPRS; tes migrasi dan tes KHS/KRS resmi yang dijalankan lulus. |

## Rincian

### 1. Endpoint API dan role access control

Pemeriksaan statis pada empat router menemukan **64 endpoint**:

- **Admin (27):** seluruh route `/admin/...` mensyaratkan role `admin`.
- **Dosen (6):** lima route mensyaratkan role `dosen`; `GET /dosen/mahasiswa` mengizinkan `dosen` dan `admin`.
- **Mahasiswa (25):** route mahasiswa mensyaratkan role `mahasiswa`, kecuali dua route verifikasi KRS resmi yang memang publik dan divalidasi dengan token verifikasi.
- **Auth (6):** registrasi dan login bersifat publik; profil, `/auth/me`, dan logout memerlukan pengguna terautentikasi.
- Health check `/api/health` juga publik.

`get_current_user` memvalidasi JWT, status akun, role saat ini, serta versi token. Endpoint dokumen/KRS mahasiswa memfilter kepemilikan dokumen/rencana; tes RBAC menguji penolakan akses lintas mahasiswa. Tes juga memeriksa akses mahasiswa terhadap route admin. Cakupan tersebut memberi bukti atas pola kontrol akses, tetapi **bukan** pengujian positif/negatif lengkap untuk setiap endpoint dan semua kombinasi role.

Referensi: [routes](../backend/app/api/routes), [deps.py](../backend/app/deps.py), [test_api_rbac.py](../backend/tests/test_api_rbac.py).

### 2. PostgreSQL dan kompatibilitas koneksi

- Dependency `psycopg[binary]` dipasang untuk koneksi PostgreSQL.
- URL `postgres://` dan `postgresql://` dinormalisasi ke driver `postgresql+psycopg`.
- Docker Compose lokal menjalankan PostgreSQL 16; contoh konfigurasi cloud mendukung PostgreSQL eksternal, termasuk Supabase dan opsi TLS `sslmode=require`.
- Backend menggunakan SQLite secara default untuk pengembangan lokal, dan secara khusus mengalihkan hostname Docker `db` ke SQLite bila backend dijalankan langsung di host.
- Unit test memeriksa normalisasi URL PostgreSQL, tetapi migrasi dan seluruh workflow pada suite ini diuji dengan SQLite, bukan server PostgreSQL.

**Belum diverifikasi:** koneksi langsung ke PostgreSQL, TLS/SSL provider, serta migrasi pada PostgreSQL nyata. Percobaan Docker tidak dapat dilanjutkan karena Docker daemon/engine tidak aktif pada mesin pemeriksaan.

Referensi: [requirements.txt](../backend/requirements.txt), [database.py](../backend/app/database.py), [config.py](../backend/app/config.py), [docker-compose.yml](../docker-compose.yml), [docker-compose.cloud.yml](../docker-compose.cloud.yml), [test_database_config.py](../backend/tests/test_database_config.py), [test_migrations.py](../backend/tests/test_migrations.py).

### 3. Penyimpanan dokumen PDF, KHS, dan KRS resmi

- File KHS yang diunggah, data hasil parsing, dan status konfirmasi disimpan pada tabel `khs_documents`; batas unggahan KHS adalah 20 MB.
- Dokumen KRS yang diunggah disimpan pada tabel `krs_documents`; batas unggahan KRS adalah 10 MB.
- PDF KRS resmi beserta token verifikasi, hash, dan waktu penerbitan disimpan pada tabel `official_krs_documents`.
- Kolom konten dokumen menggunakan BLOB database (`LargeBinary`), sehingga dokumen mengikuti persistence dan backup database. Tidak ditemukan konfigurasi object storage atau media volume terpisah.
- URL verifikasi QR memakai token bertanda tangan; tes memeriksa token tamper dan penolakan dokumen KRS resmi yang sudah tidak sesuai dengan rencana studi terbaru.

**Implikasi operasional:** ukuran database bertambah seiring unggahan dokumen. Atur kapasitas, retensi, dan backup untuk database; pastikan provider database tidak menghapus data saat container aplikasi diganti.

Referensi: [models.py](../backend/app/models.py), [mahasiswa.py](../backend/app/api/routes/mahasiswa.py), [official_krs.py](../backend/app/services/official_krs.py), [test_official_krs.py](../backend/tests/test_official_krs.py).

### 4. Dependency OCR: Poppler dan Tesseract

Image backend Docker menginstal `poppler-utils`, `tesseract-ocr`, dan `tesseract-ocr-ind`. Parser memanggil Poppler untuk mengubah halaman PDF menjadi gambar dan Tesseract dengan bahasa `ind+eng` untuk OCR.

Pada host lokal yang diperiksa, modul Python `pdf2image` dan `pytesseract` tersedia, tetapi executable `pdftoppm`, `pdftocairo`, dan `tesseract` tidak ditemukan pada PATH. Karena itu:

- OCR **tersedia dalam image Docker** berdasarkan definisi Dockerfile.
- OCR untuk PDF scan/gambar **belum siap pada eksekusi langsung di host ini** sampai binary Poppler dan Tesseract, termasuk data bahasa Indonesia dan Inggris, dipasang dan dapat ditemukan oleh proses.
- Tes parser yang dijalankan menggunakan mock untuk jalur OCR; tes tersebut tidak membuktikan keberhasilan OCR end-to-end dengan executable sistem.

PDF yang teksnya dapat dipilih dapat diekstrak tanpa OCR; PDF scan dan gambar membutuhkan dependency sistem tersebut.

Referensi: [backend Dockerfile](../backend/Dockerfile), [root Dockerfile](../../Dockerfile), [khs_parser.py](../backend/app/services/khs_parser.py), [test_khs_parser.py](../backend/tests/test_khs_parser.py).

### 5. Kebutuhan API Gemini

`GEMINI_API_KEY` tidak wajib untuk menjalankan backend. Jika tidak diisi, aplikasi menghasilkan penjelasan fallback lokal; jika tersedia, backend memanggil Gemini menggunakan model dari `GEMINI_MODEL` (default `gemini-2.0-flash-lite`).

Dengan demikian, Gemini hanya diperlukan untuk penjelasan rekomendasi berbasis layanan eksternal. Tanpa key atau ketika layanan tidak tersedia, fitur penjelasan tetap memberi fallback, tetapi hasilnya bukan keluaran Gemini. Ketersediaan jaringan, kuota, dan validitas key tidak diuji dalam pemeriksaan ini.

Referensi: [ai_explainer.py](../backend/app/ai_explainer.py), [config.py](../backend/app/config.py), [env.cloud.example](../env.cloud.example).

### 6. Startup backend, konfigurasi environment, dan health check

- FastAPI menjalankan migrasi Alembic hingga `head`, lalu seed katalog/akun yang diizinkan, pada startup aplikasi.
- Docker Compose lokal menunggu health check PostgreSQL (`pg_isready`) sebelum memulai backend.
- Konfigurasi production memvalidasi secret JWT/QR, seed akun demo, dan URL HTTPS publik untuk verifikasi KRS.
- Render diarahkan ke `/api/health`.
- Endpoint health mengembalikan status statis aplikasi. Ia tidak melakukan query database, sehingga **tidak cukup untuk mendeteksi koneksi database yang terputus setelah startup**. Kegagalan migrasi saat startup memang menghalangi startup, tetapi health check berjalan tidak membuktikan database tetap sehat.

**Saran:** tambahkan readiness check yang menguji koneksi database secara ringan bila platform perlu membedakan aplikasi hidup dari database siap.

Referensi: [main.py](../backend/app/main.py), [config.py](../backend/app/config.py), [database.py](../backend/app/database.py), [docker-compose.yml](../docker-compose.yml), [render.yaml](../../render.yaml).

### 7. Persistence database saat container restart

- Compose lokal menyimpan data PostgreSQL pada named volume `pgdata`, sehingga restart/recreate container biasa tidak menghapus database.
- Konfigurasi cloud tidak menjalankan container database; persistence disediakan oleh database PostgreSQL eksternal.
- Dokumen ikut tersimpan di database yang sama. Tidak ada filesystem dokumen aplikasi yang perlu dipertahankan secara terpisah.
- Menghapus volume database secara eksplisit, misalnya dengan `docker compose down -v`, tetap akan menghapus data lokal. Backup tetap diperlukan.

### 8. Hasil tes alur mahasiswa, dosen, admin, dan migrasi (pemeriksaan awal 10 November 2026 — historis)

Perintah yang dijalankan pada pemeriksaan awal:

```text
cd CourseRecomV2/backend
python -m pytest -q
```

Hasil historis pada pemeriksaan awal (bukan hasil terbaru):

```text
72 passed, 1 failed
```

Hasil tersebut telah disupersede oleh retest CI 1 Desember 2026 yang tercatat pada bagian pembaruan terbaru di atas.

Kegagalan:

- `tests/test_kprs_workflow.py::test_kprs_revalidates_reserves_capacity_and_releases_cancelled_seats`
- Pengajuan KPRS pertama diharapkan sukses (`201`), tetapi API menolak dengan `422`: `Mata kuliah wajib harus tetap ada di KRS: <kode mata kuliah>`.
- Validator KRS memang mengharuskan seluruh mata kuliah yang ditandai wajib dalam rekomendasi tetap dipilih. Pesan kegagalan menunjukkan course awal dalam fixture tes dianggap wajib, sedangkan alur tes mencoba menggantinya.
- Pada saat pemeriksaan awal, aturan produk belum diputuskan. Keputusan final 1 Desember 2026 menetapkan bahwa mata kuliah wajib tidak boleh dihapus/diganti. Karena itu 422 adalah perilaku yang benar; fixture test diperbaiki agar payload KPRS valid mempertahankan semua mata kuliah wajib.

Tes migrasi yang tersedia memeriksa migrasi fresh yang dapat diulang, pelestarian histori legacy, constraint, dan diagnostik orphan pada SQLite. Tes KHS, dokumen KRS, KRS resmi, RBAC, dan sebagian alur dosen/admin juga ada. Pada pemeriksaan awal, satu workflow test gagal. Setelah keputusan akademik dan perbaikan fixture, retest CI terbaru lulus 124 test. Migrasi/workflow pada PostgreSQL nyata tetap **belum diuji**.

Referensi: [test_kprs_workflow.py](../backend/tests/test_kprs_workflow.py), [academic.py](../backend/app/services/academic.py), [test_migrations.py](../backend/tests/test_migrations.py), [test_khs_workflow.py](../backend/tests/test_khs_workflow.py), [test_api_rbac.py](../backend/tests/test_api_rbac.py).

## Tindak lanjut dan status terbaru per 1 Desember 2026

1. **KPRS wajib:** keputusan telah ditetapkan; mata kuliah wajib tidak boleh dihapus/diganti. Fixture dan regression test telah diperbarui, termasuk skenario negatif 422 dan skenario valid dengan wajib tetap dipertahankan.
2. **Automated CI:** backend 124 passed/22 warnings; frontend lint/build, browser smoke, dan submission package lulus pada workflow terbaru.
3. **PostgreSQL nyata:** masih perlu migrasi dan smoke test menggunakan database PostgreSQL testing/staging sebelum deploy.
4. **OCR end-to-end:** masih perlu uji dalam backend Docker image menggunakan PDF scan dan gambar sintetis dengan bahasa `ind+eng`.
5. **Readiness database:** endpoint health saat ini tidak membuktikan koneksi database tetap sehat setelah startup; pertimbangkan readiness check sebelum kebutuhan operasional mewajibkannya.
6. **Visual dan production:** login pascalogin pada Render, alur KRS/KPRS browser penuh, halaman rekomendasi/draft yang dikunci, serta responsive desktop/tablet/mobile masih perlu diperiksa.
7. **Screenshot bukti:** smoke browser CI lulus tetapi tidak menghasilkan screenshot UI yang tersimpan; ambil screenshot aktual saat walkthrough manual.



## Adendum — keputusan aturan KRS/KPRS dan perubahan implementasi (1 Desember 2026)

### Keputusan aturan akademik

Ketentuan mata kuliah wajib telah ditetapkan:

- Mata kuliah wajib semester target harus diambil dan tidak boleh dihilangkan atau diganti.
- Sistem memasukkannya otomatis ke Draft KRS dan menguncinya dari penghapusan.
- Mata kuliah wajib tidak ditampilkan sebagai rekomendasi.
- Rekomendasi hanya menampilkan mata kuliah nonwajib yang lolos aturan akademik dan diurutkan oleh hybrid recommender.
- KPRS hanya mengubah daftar mata kuliah nonwajib; seluruh mata kuliah wajib dari KRS approved harus tetap dipertahankan.

Penolakan KPRS dengan HTTP 422 ketika payload menghilangkan mata kuliah wajib adalah perilaku backend yang sesuai aturan, bukan bug validasi yang perlu dilonggarkan.

### Perubahan pada branch kerja

Implementasi dilakukan pada branch `fix/mandatory-krs-kprs-20261201`, tanpa mengubah `main`, database production, atau deployment Render.

- Fungsi klasifikasi backend `is_mandatory_course()` menerima data Course maupun data kursus terserialisasi agar validasi dosen/KPRS dan validasi akademik memakai aturan yang sama.
- Hasil rekomendasi memisahkan mata kuliah wajib dari rekomendasi dan kandidat nonwajib yang ditolak. Mata kuliah wajib yang belum memenuhi prasyarat tetap dipertahankan dalam bucket wajib, tetapi pengajuan diblokir oleh validasi akademik.
- Validasi KRS mewajibkan semua kode mata kuliah wajib ikut serta dan menolak mata kuliah wajib yang memiliki kondisi akademik terblokir.
- Endpoint KPRS memeriksa mata kuliah wajib pada KRS approved serta mata kuliah wajib semester target sebelum menerima perubahan.
- Review dosen memakai classifier yang sama dan memeriksa agar mata kuliah wajib tidak dihilangkan pada hasil KPRS.
- Frontend menghapus kartu mata kuliah wajib dari bagian rekomendasi, menormalkan item wajib pada draft tersimpan, menampilkan penanda otomatis/terkunci pada Draft KRS, dan menggabungkan mata kuliah wajib ke payload KPRS dari KRS approved.
- Regression test akademik diperbarui agar fixture memisahkan `mandatory_courses` dari `recommendations`; test tambahan memeriksa mandatory course yang tidak memenuhi prasyarat.
- Test workflow KPRS diperbarui menggunakan fixture yang berisi satu mata kuliah wajib dan mata kuliah pilihan; payload yang menghilangkan wajib harus mendapat 422, sedangkan perubahan pilihan yang tetap mempertahankan wajib harus dapat diajukan.

Dokumentasi aturan lebih rinci tersedia pada [ATURAN_AKADEMIK_KRS_KPRS.md](ATURAN_AKADEMIK_KRS_KPRS.md).

### Status verifikasi setelah perubahan

**Automated CI pada branch kerja lulus.** Workflow [run 46599220861](https://github.com/munggar/CourseRecom/actions/runs/46599220861), commit `cd2b5d1b3a65c48ae8b7f49694cf2fa5b7894980`, menunjukkan:
- Backend pytest: **124 passed, 22 warnings** dalam 51.68 detik.
- Frontend lint: lulus.
- Frontend production build: lulus.
- Playwright Chromium browser smoke: lulus.
- Submission package validation: lulus.

Browser smoke berjalan terhadap backend/frontend lokal dengan SQLite sementara. Journey yang diuji meliputi login Admin, cookie session, Kelas & Jadwal, unduh template Excel, impor roster, unduh kredensial, login mahasiswa dan membuka Upload KHS, serta registrasi manual mahasiswa kedua dan login.

PostgreSQL nyata, OCR end-to-end, pengujian responsive, alur KRS/KPRS UI penuh di production, dan visual test rekomendasi/draft masih perlu diverifikasi pada environment aman. Tidak ada perubahan database production, merge ke `main`, atau deployment Render pada tahap ini. PR #39 masih draft/open.
