# CourseRecom

CourseRecom membantu mahasiswa menyusun rencana mata kuliah semester berikutnya dari riwayat KHS. Rekomendasi menggunakan gabungan minat, nilai akademik, pola pengambilan mata kuliah mahasiswa serupa, dan kurikulum; rule engine memblokir kandidat yang melanggar prasyarat, pengulangan mata kuliah yang sudah lulus, atau kuota SKS.

## Menjalankan dan deploy

### Deployment Render satu service

Aplikasi yang saat ini digunakan tersedia di [https://courserecom-api.onrender.com](https://courserecom-api.onrender.com); API menggunakan origin yang sama dengan prefix `/api` (`https://courserecom-api.onrender.com/api`). Frontend production memakai path relatif `/api`, sehingga frontend dan backend pada service gabungan tetap terhubung tanpa alamat API terpisah.

Render Blueprint hanya mendefinisikan satu Web Service, `courserecom-api`. Dockerfile root membangun frontend React dan backend FastAPI dalam satu image; FastAPI menyajikan aplikasi web di `/` dan API di `/api`. Pengguna hanya perlu satu alamat Render, tanpa proxy frontend atau service backend terpisah.

1. Di Render, buat atau perbarui Blueprint dari repository dan pilih root repository sebagai Root Directory (jangan set ke `CourseRecomV2`). Blueprint memakai `render.yaml` dan Dockerfile root.
2. Atur `DATABASE_URL` ke PostgreSQL persisten. Atur `ENVIRONMENT=production`, `SEED_DEMO_USERS=false`, serta secret `JWT_SECRET` dan `QR_VERIFICATION_SECRET` acak yang berbeda (minimal 32 karakter). Render menyediakan `RENDER_EXTERNAL_URL`; aplikasi menggunakannya otomatis untuk frontend dan URL verifikasi QR. Jangan isi `FRONTEND_URL` atau `PUBLIC_API_BASE_URL` kecuali menggunakan domain frontend/API eksternal khusus.
3. Tunggu deploy sukses, lalu buka URL `courserecom-api.onrender.com`. Tes `https://<domain-render-anda>/api/health`; endpoint ini semestinya mengembalikan `{"status":"ok","app":"CourseRecom"}`. Halaman utama dan API kini memakai domain yang sama.
4. Jika sebelumnya ada service frontend Render terpisah, pastikan service gabungan sudah diuji sebelum menghapus service lama. Jangan hapus database lama; pergantian image atau URL tidak memindahkan data antar-database.

Pada paket Render Free, Web Service dapat sleep setelah 15 menit tanpa trafik dan request pertama setelahnya biasanya perlu menunggu proses bangun. Frontend tidak lagi memerlukan service terpisah, tetapi karena disajikan oleh Web Service yang sama, halaman frontend juga menunggu saat service sedang bangun. Filesystem Render bersifat sementara; gunakan PostgreSQL persisten, bukan SQLite lokal, untuk data production. Backend kini menolak startup production bila `DATABASE_URL` tidak mengarah ke PostgreSQL melalui driver psycopg; ini sengaja mencegah aplikasi diam-diam menyimpan data ke SQLite sementara.

Jalankan stack lokal dengan Docker:

```bash
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend dan API docs: http://localhost:8000/docs
- PostgreSQL lokal Docker: localhost:5432

Salin `.env.example` ke `.env` untuk development lokal. Akun demo hanya di-seed pada environment `development`/`testing`; jangan gunakan konfigurasi development di production. Deployment publik wajib memakai `ENVIRONMENT=production`, `SEED_DEMO_USERS=false`, `JWT_SECRET` dan `QR_VERIFICATION_SECRET` acak yang berbeda (masing-masing minimal 32 karakter), serta `PUBLIC_API_BASE_URL` HTTPS publik berakhiran `/api`. Di Render, `PUBLIC_API_BASE_URL` dan `FRONTEND_URL` otomatis memakai `RENDER_EXTERNAL_URL` jika tidak diatur manual. Frontend production dibangun dengan `VITE_API_BASE_URL=/api`; API memakai origin yang sama.

Pengaturan utama:

```env
JWT_SECRET=replace-with-a-long-random-secret
QR_VERIFICATION_SECRET=replace-with-a-different-long-random-secret
POSTGRES_PASSWORD=replace-with-a-strong-database-password
FRONTEND_URL=https://course.example.edu
PUBLIC_API_BASE_URL=https://api.example.edu/api
VITE_API_BASE_URL=/api
API_PROXY_TARGET=https://api.example.edu
RECOMMENDATION_WEIGHTS={"similar_students":0.30,"academic_history":0.25,"interest":0.20,"curriculum":0.15,"course_pattern":0.10}
PASSING_GRADES=A,A-,B+,B,B-,C+,C,C-,D
TOTAL_CURRICULUM_SKS=144
```

Secara default, Docker Compose menggunakan PostgreSQL lokal dalam container. Saat backend dijalankan langsung di luar Docker, `DATABASE_URL` dapat memakai SQLite untuk pengembangan lokal.

### PostgreSQL cloud gratis (Supabase)

Aplikasi menggunakan SQLAlchemy dan PostgreSQL; Supabase dapat dipakai sebagai database cloud tanpa mengubah model atau endpoint. Kredensial database hanya dipasang pada backend—jangan masukkan `DATABASE_URL` ke frontend atau commit ke repository.

1. Buat proyek PostgreSQL di [Supabase](https://supabase.com/dashboard). Salin connection string dari **Connect**. Untuk backend hosting yang hanya mendukung IPv4, pilih **Session pooler**; gunakan detail host, port, dan user yang diberikan dashboard. Supabase Free menyediakan database 500 MB dan dapat menjeda proyek setelah satu minggu tanpa aktivitas, jadi periksa batas terbaru sebelum penggunaan produksi.
2. Salin `env.cloud.example` menjadi `env.cloud`, lalu isi `DATABASE_URL` dengan connection string proyek. Format `postgresql://` Supabase didukung dan otomatis diarahkan ke driver psycopg yang sudah dipasang. Gunakan koneksi TLS (`sslmode=require`) dan URL-encode karakter khusus pada password.
3. Isi `JWT_SECRET` dengan nilai acak yang kuat, `FRONTEND_URL` dengan origin frontend, dan `API_PROXY_TARGET` dengan origin backend (tanpa `/api`); `VITE_API_BASE_URL` tetap `/api`. Untuk menjalankan container aplikasi memakai database Supabase:

   ```powershell
   Copy-Item env.cloud.example env.cloud
   # Edit env.cloud dengan kredensial dan URL deployment Anda.
   docker compose --env-file env.cloud -f docker-compose.cloud.yml up --build
   ```

   Konfigurasi cloud ini tidak membuat container database lokal. Deploy API dan frontend ke penyedia hosting yang dipilih dengan environment variable yang sama; `API_PROXY_TARGET` harus ditetapkan saat image frontend dibangun.
4. `env.cloud.example` memakai `ENVIRONMENT=production` dan `SEED_DEMO_USERS=false`, sehingga akun demo/password publik dan katalog dummy tidak dibuat di production. Isi `PUBLIC_API_BASE_URL` dengan URL API HTTPS publik berakhiran `/api`; URL ini yang ditanamkan ke QR, bukan hostname internal Docker. Saat database masih kosong, `BOOTSTRAP_ADMIN_NIM`, `BOOTSTRAP_ADMIN_NAME`, dan `BOOTSTRAP_ADMIN_PASSWORD` membuat satu akun admin awal. Simpan password itu sebagai secret hosting dan hapus/nonaktifkan nilainya sesudah admin berhasil dibuat. Setelah admin pertama berhasil masuk, impor katalog kurikulum resmi dari halaman Admin. Seed akun dan katalog dummy hanya aktif pada environment `development`/`testing`.

Backend menjalankan migrasi Alembic saat startup. Migrasi mempertahankan histori yang ada dan berhenti dengan diagnostik jika menemukan foreign key orphan atau beberapa KRS pending yang melanggar constraint unik; perbaiki/backup database sebelum retry, jangan hapus histori untuk memaksa migrasi. Baseline migration tidak menyediakan downgrade otomatis. Uji dan backup setiap database lama sebelum production deployment; data dari PostgreSQL/SQLite lain tidak otomatis dipindahkan. `DATABASE_URL` harus berada di backend Render Environment dan tidak boleh dikomit ke Git. Jangan mengubah target database aktif sebelum memastikan database lama dan backup yang tersedia.

Supabase Free saat ini mencantumkan batas 500 MB dan jeda setelah satu minggu tidak aktif: [harga/paket Supabase](https://supabase.com/pricing). Petunjuk connection string dan pilihan koneksi IPv4/IPv6 ada di [dokumentasi koneksi database Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres).

OpenAPI, Swagger, dan ReDoc hanya tersedia di development/testing; semuanya dinonaktifkan pada production. CORS production memakai `FRONTEND_URL` serta origin tambahan eksplisit di `CORS_ALLOWED_ORIGINS` (pisahkan dengan koma). Login dibatasi oleh `LOGIN_RATE_LIMIT_ATTEMPTS`, `LOGIN_RATE_LIMIT_WINDOW_SECONDS`, dan `LOGIN_RATE_LIMIT_COOLDOWN_SECONDS`.

## Akun demo

- Mahasiswa: `2203001` / `password123`
- Dosen PA: `pa001` / `password123`
- Admin Prodi: `admin` / `password123`

Admin Prodi membuat akun mahasiswa melalui **Impor & Akun Mahasiswa** dengan roster resmi Excel atau CSV. Pendaftaran mandiri ditutup. Di produksi, mahasiswa membutuhkan roster aktif yang sudah diverifikasi melalui impor Admin. Akun yang hanya ditautkan oleh migrasi lama perlu dicocokkan dengan roster resmi sebelum dapat masuk. Impor ulang data yang cocok mempertahankan password. Lihat [panduan akun dan pemulihan](docs/ONBOARDING_FLOW.md).

Hasil uji lokal terbaru dan cakupan pengujian tersedia di [hasil pengujian](docs/TEST_RESULTS.md). Angka dalam laporan bertanggal lama merujuk ke versi saat laporan tersebut dibuat.

Peminatan STI yang aktif adalah **Manajemen Sistem Informasi** dan **Kecerdasan Bisnis**. Admin dapat mengubah pilihan per program studi dari halaman **Manajemen Data → Pilihan Peminatan per Program Studi** dengan menyimpan objek JSON berisi array label. Kategori mata kuliah berawalan `Peminatan ` akan cocok dengan label peminatan yang dipilih.

## Alur KHS mahasiswa

1. Mahasiswa masuk dan memilih **Upload KHS**.
2. Unggah satu PDF lengkap atau maksimal 10 foto halaman KHS berformat JPG, PNG, WEBP, TIFF, atau BMP (total maksimal 20 MB). Backend memeriksa format dan ukuran, mengekstrak teks atau menjalankan OCR lokal, lalu membentuk pratinjau per semester.
3. Periksa/koreksi NIM, nama, program studi, IPK, IP semester, kode/nama mata kuliah, SKS, nilai, dan grade. Data yang belum terdeteksi dapat dilengkapi; mata kuliah atau semester juga dapat ditambahkan.
4. Pilih konfirmasi untuk menyimpan. Sebelum konfirmasi, isi hasil ekstraksi hanya berstatus `pending` dan belum masuk ke riwayat akademik. Konfirmasi berikutnya mengganti riwayat aktif dengan KHS lengkap terbaru.
5. Semester terakhir diambil dari semester tertinggi yang berisi mata kuliah; target rekomendasi adalah semester berikutnya.

Parser mendukung PDF KHS dengan teks yang dapat dipilih, termasuk format `Semester N` dan laporan **Histori Nilai Mahasiswa UHAMKA** dengan baris nomor, kode, nama mata kuliah, SKS, nilai, serta kelompok semester `Gasal`/`Genap`. Semester pada laporan tersebut ditentukan dari penanda tahun akademik; kode mata kuliah numerik dan nilai OCR seperti `Cc` yang merepresentasikan `C` juga ditangani. PDF scan dan gambar diproses oleh Tesseract lokal dengan bahasa Indonesia/Inggris. OCR gambar mencoba beberapa segmentasi tabel/teks dengan praproses kontras dan ketajaman, lalu memilih hasil dengan baris mata kuliah yang paling dikenali. Gambar dibatasi maksimal 12 megapiksel per halaman. Foto sebaiknya tegak, tajam, tidak terpotong, dan menampilkan seluruh tabel dengan pencahayaan rata. Template dokumen kampus dan kualitas foto dapat berbeda; karena itu hasilnya harus selalu ditinjau, dan dokumen yang tidak dapat dikenali akan ditolak dengan petunjuk untuk mengambil ulang foto, bukan disimpan sebagai riwayat yang seolah valid. File asli disimpan sebagai BLOB bersama hash, hasil ekstraksi, dan status konfirmasi KHS.

## Rekomendasi dan aturan akademik

- Mata kuliah kandidat berasal dari katalog aktif yang dikelola admin. Semester yang sama pada beberapa periode tetap didukung untuk mata kuliah pilihan.
- Rule engine menetapkan grade A, B, C, dan D sebagai lulus; grade di bawah D tidak lulus. Prasyarat diselesaikan berdasarkan riwayat grade, termasuk normalisasi kode yang memiliki nol ganda. Mata kuliah yang belum lulus ditampilkan sebagai wajib diulang pada Semester Antara setelah semester genap, bukan sebagai rekomendasi semester reguler.
- Batas pengambilan per semester mengikuti IPK: IPK ≥ 3,35 mendapat maksimum 24 SKS; IPK ≥ 3,00 dan < 3,35 maksimum 22 SKS; IPK < 3,00 maksimum 20 SKS. Jika IPK belum tersedia, batas konservatif 20 SKS diterapkan. Aturan ini divalidasi pada rekomendasi dan saat pengajuan KRS ke dosen PA.
- IPK mengikuti rata-rata IPS bila tidak ada pengulangan. Jika satu kode mata kuliah muncul di beberapa semester, sistem menghitung IPK dari nilai terakhir setiap kode dengan bobot SKS, termasuk ketika nilai terakhir gagal. SKS lulus dihitung sekali untuk setiap kode yang pernah lulus.
- Draft, pengajuan, persetujuan, serta perubahan KPRS divalidasi ulang terhadap prasyarat, semester, duplikasi, batas SKS, kelulusan terdahulu dan kapasitas. KPRS yang menunggu keputusan mereservasi kursi tambahan sampai dibatalkan atau diproses.
- Migrasi `20261222_09` memulihkan enam mata kuliah inti dari jadwal lama. Migrasi `20261222_10` melengkapi [katalog STI dari Excel Admin](backend/alembic/data/20261222_sti.csv) dengan 83 kode unik. Aturan aktif menganggap mata kuliah bertipe Pengayaan sebagai pilihan walaupun kolom Keterangan berisi label wajib. Karena dua mata kuliah Bahasa Jepang memiliki tipe Pengayaan dan keterangan `Wajib Semester 5`, jumlah aktif semester 5 adalah 6 mata kuliah wajib dan 13 SKS. Keputusan tertulis Prodi belum ditemukan. Setelah keputusan tersedia, Admin dapat mengatur `STI_SEMESTER_FIVE_JAPANESE_MANDATORY=true` untuk menetapkan keduanya wajib semester 5. Nilai bawaan `false` mempertahankan aturan Jenis_MK sampai keputusan itu ada. Katalog bawaan tetap mempertahankan entri tambahan yang pernah dibuat di luar Excel serta kelas dan kapasitas yang sudah ada.
- Mahasiswa baru STI angkatan aktif yang terverifikasi di daftar resmi, terdaftar di semester 1 dan belum memiliki riwayat nilai dapat menyusun KRS pertama tanpa KHS. Semester berikutnya mengikuti KHS terkonfirmasi. Semester 1–4 hanya menampilkan MK wajib. Jenis Pengayaan dan Peminatan dapat dipilih/direkomendasikan pada semester 5–8, dibatasi lagi oleh semester yang tercatat pada katalog. Peminatan harus sesuai pilihan mahasiswa. Pilihan Prodi bertanda pilih salah satu dibatasi satu per semester.
- Praktik Kerja membutuhkan lebih dari 100 SKS lulus. Skripsi semester 8 bernilai 6 SKS. Syaratnya meliputi 75% SKS kurikulum, IPK minimal 2,75, maksimal satu nilai D, Praktik Kerja dan kelulusan ujian proposal. Admin mencatat atau mencabut verifikasi proposal pada baris mahasiswa di dashboard sesuai berita acara. Perubahan tercatat di log audit.

### Penyimpanan dan retensi KHS

KHS yang diunggah disimpan di kolom BLOB `khs_documents.content`, termasuk saat statusnya masih pending dan setelah dikonfirmasi. Mahasiswa dapat membuang dokumen pending melalui endpoint penghapusan. Tidak ada pekerjaan otomatis yang menghapus dokumen setelah masa tertentu, dan endpoint mahasiswa tidak menghapus dokumen confirmed. Hapus akun mahasiswa melalui Admin menghapus data terkait sesuai relasi database. Masa retensi formal dan jadwal penghapusan belum ditetapkan oleh pengelola; jangan menganggap perilaku saat ini sebagai kebijakan retensi yang disetujui.
- Prasyarat “Prinsip Sistem dan Teknologi Informasi” untuk `03045042` dan “Manajemen Informasi Perusahaan” untuk `03045050` belum memiliki kode yang cocok di Excel. Keduanya tampil sebagai teks dan perlu pemeriksaan PA sampai prodi mengonfirmasi padanannya. Admin dapat melengkapi kode prasyarat pada katalog.
- Prasyarat, kategori, dan keterangan dari katalog ditampilkan pada rekomendasi mahasiswa.
- Halaman Minat & Profil hanya menyediakan peminatan Manajemen Sistem Informasi dan Kecerdasan Bisnis. Peminatan dicocokkan dengan kategori peminatan terkait pada katalog dan memengaruhi skor rekomendasi; format minat lama yang relevan tetap dikenali.
- Dashboard Dosen PA menampilkan akun mahasiswa dari database beserta status KHS dan sebaran dua peminatan yang dihitung dari profil terdaftar; tidak ada tombol halaman terpisah atau statistik demo.
- Mahasiswa dapat mengajukan mata kuliah rekomendasi valid dari draft KRS ke dosen PA. Halaman **Bimbingan Mahasiswa** memuat semua pengajuan, alasan rekomendasi, prasyarat dan profil mahasiswa; dosen dapat menambahkan catatan serta menyetujui atau meminta revisi. Status/catatan review tersimpan dan dapat dilihat mahasiswa.
- KRS yang telah disetujui terkunci untuk semester tersebut. Frontend menonaktifkan perubahan draft dan backend menolak pengajuan ulang; validasi server juga menolak jumlah SKS di atas batas berdasarkan IPK.
- Navigasi utama menggunakan ikon SVG Lucide, navbar tetap di atas, dan notifikasi interaktif tampil sebagai toast. Menu navigasi pada layar sempit memakai dropdown yang dapat ditutup dengan klik di luar atau Escape.
- Content-based score mempertimbangkan minat, performa pada mata kuliah prasyarat (atau IPK bila tidak tersedia), dan relevansi kurikulum. Collaborative score menggunakan pola mata kuliah semester target dari maksimal 20 mahasiswa lain dengan riwayat dan grade yang paling mirip.
- Bila pembanding belum tersedia, sistem menyesuaikan bobot faktor yang datanya tersedia. Nilai faktor terukur sebesar nol tetap masuk perhitungan.
- Bobot di `RECOMMENDATION_WEIGHTS` dinormalisasi dan dapat diatur. Kebijakan grade lulus di `PASSING_GRADES` dapat disesuaikan dengan aturan akademik kampus.
- Admin dapat mengubah, menambah, dan menonaktifkan semua data mata kuliah. Impor Excel (`.xlsx`) mendukung kolom `semester`, `kode_mk`, `nama_mk`, `kategori`, `sks`, `Mata Kuliah Prasyarat`, dan `Keterangan / Catatan`; impor Excel mengganti katalog aktif secara keseluruhan. Kode berulang digabung dan seluruh semester penawarannya tetap disimpan. Impor CSV tetap mendukung format lama dan memperbarui katalog tanpa mengganti baris yang tidak ada di CSV. Admin juga dapat membangun versi model; riwayat versi menyimpan jumlah record dan metrik Precision@5/Recall@5 hasil evaluasi transisi semester yang tersedia. Jika data belum cukup, metrik dilaporkan `null` dengan status `insufficient_history`.
- LLM tidak menentukan skor atau validitas akademik dan tidak dibutuhkan untuk menjalankan sistem. Alasan yang ditampilkan berasal dari faktor model dan rule engine.

### Format CSV kurikulum

Kolom wajib: `code,name,sks,semester,category`. Kolom opsional: `description,day,time,prerequisite_codes`. Beberapa kode prasyarat dapat dipisahkan dengan koma. Excel dapat memakai header Indonesia yang disebutkan di atas; teks nama mata kuliah prasyarat dicocokkan ke kode kurikulum saat impor.

## Endpoint utama

Semua endpoint selain health dan login memerlukan token Bearer. Endpoint mahasiswa hanya tersedia untuk peran mahasiswa; endpoint pengelolaan model/katalog memerlukan admin.

| Method | Path | Fungsi |
|---|---|---|
| `POST` | `/api/auth/login` | Login |
| `POST` | `/api/auth/register` | Dihentikan (HTTP 410); akun mahasiswa hanya dibuat dari roster Admin |
| `GET` | `/api/auth/me` | Pengguna aktif |
| `GET` | `/api/auth/program-interests` | Katalog minat/peminatan yang berlaku |
| `GET` | `/api/admin/student-roster/template.xlsx` | Mengunduh template roster Excel (khusus Admin) |
| `POST` | `/api/admin/student-roster/import` | Memvalidasi roster Excel/CSV dan membuat akun mahasiswa |
| `GET` | `/api/admin/student-roster` | Ringkasan data roster dan akun yang dibuat |
| `POST` | `/api/admin/students/{nim}/reset-password` | Reset password akun roster aktif (Admin, verifikasi identitas langsung, kredensial satu kali) |
| `POST` | `/api/mahasiswa/khs/preview` | Unggah satu PDF atau beberapa gambar dan simpan pratinjau sementara |
| `GET` | `/api/mahasiswa/khs` | Status dan hasil ekstraksi dokumen milik mahasiswa |
| `POST` | `/api/mahasiswa/khs/{id}/confirm` | Validasi koreksi dan konfirmasi riwayat |
| `GET` | `/api/mahasiswa/profil` | Profil akademik dari KHS yang dikonfirmasi |
| `PUT` | `/api/mahasiswa/profil` | Memperbarui minat |
| `GET` | `/api/mahasiswa/rekomendasi` | Profil, rekomendasi valid, kandidat ditolak, faktor dan model |
| `PUT` | `/api/mahasiswa/rencana-studi/draft` | Menyimpan draft KRS di server tanpa mengunci kursi |
| `GET` | `/api/admin/courses` | Katalog kurikulum |
| `POST` | `/api/admin/courses` | Menambah mata kuliah |
| `PUT` | `/api/admin/courses/{code}` | Mengubah data mata kuliah |
| `DELETE` | `/api/admin/courses/{code}` | Menonaktifkan mata kuliah |
| `POST` | `/api/admin/import-data` | Impor katalog Excel atau CSV |
| `POST` | `/api/admin/model/train` | Membuat versi dan mengevaluasi model similarity |
| `GET` | `/api/admin/model/versions` | Riwayat versi model |
| `GET` | `/api/admin/evaluasi` | Metrik evaluasi versi terbaru |

Endpoint kompatibilitas `GET /api/rekomendasi` tetap tersedia dan hanya mengembalikan kandidat yang lolos rule engine.

## Pengembangan tanpa Docker

Backend memerlukan Python 3.12+, Poppler, Tesseract, serta paket Python di `backend/requirements.txt` untuk OCR. Tanpa executable OCR, PDF teks tetap dapat dibaca, tetapi PDF scan memerlukan instalasi tersebut.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

```powershell
cd frontend
npm install
npm run dev -- --host 0.0.0.0
```

Saat startup, migrasi Alembic meng-upgrade schema dan menambahkan struktur yang belum ada dengan mempertahankan data historis. Untuk deployment dengan PostgreSQL, backup database sebelum upgrade dan uji pada salinan database versi lama terlebih dahulu. Tes SQLite tersedia di `backend/tests`; pengujian PostgreSQL dan deployment Docker harus dijalankan pada environment yang tersedia.

Pemeriksaan front-end: `cd frontend && npm run test && npm run lint && npm run build`. Browser E2E membutuhkan paket Playwright dan Chromium: `python -m pip install -r e2e/requirements.txt`, `python -m playwright install chromium`, lalu `python e2e/run_browser_smoke.py` dari folder `CourseRecomV2`.
