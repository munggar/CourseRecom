# 03 - Database

## Ringkasan

Aplikasi memakai SQLAlchemy. SQLite digunakan untuk pengembangan lokal; PostgreSQL dikonfigurasi untuk deployment. Skema berkembang melalui migrasi Alembic. Koneksi PostgreSQL production dan prosedur backup-restore harus diuji pada environment yang ditetapkan sebelum rilis.

## Tabel domain

| Tabel | Keterangan |
|---|---|
| users | Akun, role, profil dan identitas akademik |
| courses | Katalog mata kuliah dan prasyarat |
| student_records | Histori mata kuliah dan nilai |
| recommendation_cache | Hasil kandidat/rekomendasi tersimpan |
| khs_documents | Dokumen dan hasil parsing KHS |
| study_plans | Draft/pengajuan rencana studi |
| advisor_course_feedback | Masukan Dosen PA per mata kuliah |
| recommendation_model_versions | Versi metode/model dan metrik tercatat |
| krs_documents | Dokumen KRS yang diunggah |
| audit_logs | Catatan tindakan pengguna/admin |
| system_settings | Konfigurasi aplikasi |
| official_krs_documents | Dokumen resmi, hash, dan token verifikasi |
| course_classes | Kelas, dosen, ruang, jadwal, kapasitas |
| kprs_requests | Permintaan perubahan KRS |
| rooms | Direktori ruang dan status verifikasi |
| lecturer_directory | Direktori dosen |
| student_roster_entries | Roster resmi dan tautan akun mahasiswa |

ERD konseptual ada pada ERD.md. Relasi foreign key rinci harus diperiksa pada models.py dan migrasi.

## Backup dan privasi

- Jangan menyerahkan courserecom.db atau dump database yang berisi data mahasiswa.
- Data KHS/KRS dapat disimpan sebagai BLOB; ukuran database dan kebijakan retensi perlu diperhatikan.
- Buat backup database sebelum migrasi/deploy; uji restore di environment terisolasi.
- Gunakan data sintetis atau anonymized untuk presentasi dan screenshot.
- Rahasia koneksi, JWT secret, QR verification secret, dan password tidak boleh masuk GitHub atau arsip pengumpulan.

## Migrasi

Migrasi Alembic memeriksa relasi orphan dan kondisi data tertentu sebelum membuat constraint. Baseline menyatakan tidak menyediakan downgrade otomatis. Jangan memaksa migrasi dengan menghapus histori; backup dan remediasi data secara eksplisit.
