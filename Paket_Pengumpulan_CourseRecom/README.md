# Paket Pengumpulan Proyek CourseRecom

Tanggal penyusunan: 15 Desember 2026  
Repository sumber: https://github.com/munggar/CourseRecom  
Basis source yang ditinjau: main, commit 432d21889d653435ee860e7e940c80b54283dee1 (8 Desember 2026).  
Kelompok: Kelompok 2 (verifikasi terhadap format kelas).

## Susunan sembilan bagian

1. 01_Laporan_Proyek — laporan, ruang lingkup, arsitektur, metode, hasil, dan batasan.
2. 02_Source_Code — petunjuk memperoleh source lengkap dan struktur proyek.
3. 03_Database — model data, ERD konseptual, migrasi, backup, dan keamanan.
4. 04_Pengujian_dan_Bug — hasil CI, skenario uji, temuan, dan checklist screenshot.
5. 05_Scoping_Review — ruang lingkup literatur, protokol, pencarian, dan status screening.
6. 06_Matriks_Artikel — template ekstraksi artikel.
7. 07_Panduan_Aplikasi — petunjuk mahasiswa, Dosen PA, Admin Prodi, dan instalasi.
8. 08_Presentasi — alur dan bahan presentasi.
9. 09_Kontribusi_Individu — peran tim dan bukti yang perlu disiapkan.

## Ringkasan bukti CI

Workflow pada commit basis 8 Desember 2026: backend 135 passed dengan 24 warnings; frontend lint 0 errors dan 5 warnings; frontend build berhasil (1.900 modul); browser E2E smoke lulus; pemeriksaan paket source lulus. Keempat job berstatus success.

Run: https://github.com/munggar/CourseRecom/actions/runs/48052613498

Hasil tersebut bukan bukti bahwa semua interaksi browser, PostgreSQL production, backup-restore, atau penerimaan pengguna telah diuji.

## Perolehan source code

Source lengkap tetap berada di repository ini dan tidak diduplikasi dalam folder dokumentasi. Gunakan GitHub Code → Download ZIP atau clone repository. File database lokal, environment rahasia, kredensial impor, node_modules, cache, dan build output tidak diperlukan untuk penyerahan source.

## Status kelengkapan dan integritas

Paket dokumentasi sudah disiapkan, tetapi belum boleh disebut 100% siap submit sampai screenshot aplikasi yang benar-benar dijalankan, administrasi kelas, persetujuan protokol scoping review, ekspor database ilmiah, dan screening artikel diverifikasi.

Catatan penting:
- Jangan menyerahkan database courserecom.db, data akademik/mahasiswa, .env, password, token, API key, atau connection string.
- Gunakan data sintetis/anonymized untuk demo.
- Matriks artikel sengaja kosong; jangan mengisi sitasi/hasil yang belum diverifikasi.
- Route backend saat ini menonaktifkan POST /api/auth/register dengan HTTP 410. README/changelog lama memuat alur pendaftaran yang tidak konsisten; lihat panduan aplikasi.
- Angka CI merujuk pada 8 Desember 2026, bukan test lokal yang diulang pada tanggal laporan.

## Checklist sebelum dikumpulkan

- [ ] Lengkapi mata kuliah, kelas, dosen pengampu, dan administrasi kelompok.
- [ ] Ambil screenshot aplikasi nyata tanpa data pribadi/secret.
- [ ] Cocokkan fitur dengan proposal/WBS final dan instruksi dosen.
- [ ] Finalisasi protokol scoping review dan konfirmasi reviewer kedua.
- [ ] Impor hasil pencarian ilmiah dan screening sesuai protokol.
- [ ] Isi matriks hanya dari artikel yang telah diverifikasi/dibaca.
- [ ] Minta seluruh anggota menyetujui deskripsi kontribusinya.
- [ ] Samakan nama kelompok dan identitas tim di semua dokumen.
