# Laporan Proyek CourseRecom

## Identitas

| Elemen | Keterangan |
|---|---|
| Nama aplikasi | CourseRecom |
| Jenis | Aplikasi web sistem pendukung keputusan perencanaan mata kuliah berbasis riwayat akademik |
| Pengguna | Mahasiswa, Dosen Pembimbing Akademik, Admin Prodi |
| Kelompok | Kelompok 2 — verifikasi dengan administrasi kelas |
| Backend | Munggar Fajar Muharram |
| Frontend | Adil Muslim Saputra |
| Ketua dan QC | Arifan Fadli |
| Repository | https://github.com/munggar/CourseRecom |
| Basis source | main commit 432d21889d653435ee860e7e940c80b54283dee1, 8 Desember 2026 |
| Tanggal laporan | 15 Desember 2026 |

## Abstrak

CourseRecom membantu mahasiswa menyusun rencana mata kuliah semester berikutnya berdasarkan riwayat Kartu Hasil Studi (KHS), kurikulum, minat akademik, dan pola pengambilan mata kuliah mahasiswa lain. Aplikasi memiliki peran mahasiswa, Dosen PA, dan Admin Prodi. Sistem menggabungkan rule engine dengan rekomendasi hybrid. Rekomendasi merupakan bahan pertimbangan, bukan pengganti keputusan akademik manusia.

Implementasi menggunakan React/Vite, FastAPI/Python, SQLAlchemy, SQLite untuk pengembangan, PostgreSQL untuk deployment, dan migrasi Alembic. Pada 8 Desember 2026, GitHub Actions mencatat 135 test backend lulus, 24 warning, frontend lint tanpa error dengan lima warning, build berhasil, browser smoke lulus, dan pemeriksaan paket lulus. Bukti tersebut tidak mencakup seluruh jalur UI, koneksi PostgreSQL production, atau evaluasi independen kualitas rekomendasi. Scoping review juga belum selesai.

## 1. Latar Belakang dan Masalah

Perencanaan mata kuliah memerlukan pemeriksaan histori KHS, kurikulum, prasyarat, beban SKS, semester, jadwal, kapasitas kelas, dan minat mahasiswa. Informasi yang tersebar menyulitkan mahasiswa menyusun rencana dan menyiapkan konsultasi Dosen PA. CourseRecom menyatukan informasi tersebut dan menambahkan alasan rekomendasi serta validasi akademik.

## 2. Tujuan

- Menyajikan kandidat mata kuliah dari histori dan profil akademik.
- Memastikan kandidat dan draft KRS diperiksa terhadap aturan akademik.
- Mendukung review, persetujuan, atau revisi oleh Dosen PA.
- Menyediakan pengelolaan roster, katalog, kelas, dosen, ruang, dan konfigurasi untuk Admin Prodi.
- Menyediakan jejak audit serta pengujian yang bisa ditelusuri.

## 3. Ruang Lingkup

Fitur yang ditemukan dalam source mencakup autentikasi dan kontrol akses; profil/minat; pengelolaan roster; unggah, preview, koreksi, dan konfirmasi KHS; katalog dan prasyarat; rekomendasi hybrid; draft/pengajuan KRS; review Dosen PA; KPRS; data kelas, jadwal, dosen, dan ruang; dokumen KRS resmi dengan verifikasi; audit log; migrasi; dan deployment.

Tidak diklaim adanya prediksi probabilitas kelulusan, peningkatan IPS/IPK, integrasi terverifikasi dengan sistem akademik eksternal, atau kualitas rekomendasi yang memenuhi target metrik tanpa evaluasi independen. Modul AI explainer belum terhubung ke jalur utama rekomendasi menurut audit repository.

## 4. Pengguna dan Hak Akses

| Peran | Fungsi |
|---|---|
| Mahasiswa | Mengelola profil/minat, mengunggah dan mengonfirmasi KHS, melihat rekomendasi, menyusun draft/pengajuan KRS, memantau hasil review. |
| Dosen PA | Meninjau histori dan rencana studi mahasiswa bimbingan, memberi persetujuan atau catatan revisi. |
| Admin Prodi | Mengelola roster/akun, katalog, kelas, dosen, ruangan, dan konfigurasi. |

Validasi role dan kepemilikan data dilakukan pula oleh backend, bukan hanya menyembunyikan menu di frontend.

## 5. Arsitektur

| Lapisan | Teknologi |
|---|---|
| Frontend | React 19, Vite 8, JavaScript, CSS |
| Backend | Python 3.12, FastAPI, Uvicorn, Pydantic, SQLAlchemy 2 |
| Database | SQLite untuk development; PostgreSQL untuk deployment |
| Migrasi | Alembic |
| Dokumen | pypdf, pdf2image/Poppler, Tesseract, Pillow |
| Operasional | Docker, Render configuration, GitHub Actions, pytest, Playwright |

## 6. Metode Rekomendasi

Sistem memakai rule engine untuk memeriksa prasyarat, status wajib sesuai semester, mata kuliah yang telah lulus/perlu diulang, kuota SKS, semester, kapasitas, serta konflik kelas/jadwal. Kandidat kemudian diperingkat oleh sinyal hybrid: similar students 30%, academic history 25%, interest 20%, curriculum 15%, dan course pattern 10% (bobot bawaan konfigurasi).

Kemiripan peer adalah heuristik dari Jaccard histori mata kuliah dan kesepakatan nilai. Skor tersebut bukan probabilitas kelulusan atau prediksi nilai. Validasi backend dijalankan kembali ketika KRS dikirim dan ditinjau.

## 7. Database

Model SQLAlchemy mendefinisikan 17 tabel domain: users, courses, student_records, recommendation_cache, khs_documents, study_plans, advisor_course_feedback, recommendation_model_versions, krs_documents, audit_logs, system_settings, official_krs_documents, course_classes, kprs_requests, rooms, lecturer_directory, dan student_roster_entries. Dokumen KHS/KRS dapat tersimpan sebagai BLOB database sehingga backup dan retensi harus memperhitungkan ukuran dokumen.

Database lokal yang ada di repository tidak disertakan dalam paket pengumpulan karena dapat mengandung data akademik. Gunakan skema dan data sintetis.

## 8. Hasil Pengujian

Workflow 8 Desember 2026 pada commit basis: 135 passed, 24 backend warnings; frontend lint 0 errors/5 warnings; Vite build sukses dengan 1.900 modul; browser smoke lulus; submission package validation lulus. Rujukan: https://github.com/munggar/CourseRecom/actions/runs/48052613498.

Batasan tersisa: validasi PostgreSQL production dan backup-restore, seluruh alur multi-role browser, serta evaluasi Precision@K/Recall@K independen belum dapat diklaim selesai.

## 9. Pembagian Peran

- Munggar Fajar Muharram — Backend Developer: API, model dan layanan backend, database/migrasi, aturan akademik, autentikasi, integrasi, serta test backend.
- Adil Muslim Saputra — Frontend Developer: UI React, navigasi dan halaman peran, form/state, integrasi API, responsivitas, lint dan build.
- Arifan Fadli — Ketua Kelompok dan QC: koordinasi, pemantauan ruang lingkup, pengecekan requirement/regresi/keamanan/dokumentasi sebelum push dan penyerahan ke dosen.

Pembagian adalah tanggung jawab yang disampaikan kelompok, bukan audit persentase kontribusi. Lengkapi dengan PR, review, catatan kerja, dan persetujuan anggota.

## 10. Kesimpulan dan Tindak Lanjut

CourseRecom telah memiliki implementasi web dengan tiga peran, rekomendasi hybrid, validasi akademik, dan CI yang lulus pada commit acuan. Sebelum penyerahan final, tim perlu mengambil screenshot aktual, menyelaraskan dokumentasi pendaftaran dengan backend, menguji PostgreSQL/backup-restore, memperluas browser E2E, dan menyelesaikan protokol serta screening scoping review. Jangan menyatakan sistem bebas bug atau mengklaim akurasi model tanpa bukti tambahan.
