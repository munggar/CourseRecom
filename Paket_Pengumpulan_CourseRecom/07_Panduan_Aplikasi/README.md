# 07 - Panduan Aplikasi CourseRecom

## Persiapan

Buka URL yang diberikan Admin Prodi. README repository menyebut https://courserecom-api.onrender.com, tetapi status layanan harus dicek kembali sebelum demo. Gunakan akun yang disiapkan/ditautkan oleh Admin dan password yang dibagikan secara privat.

**Penting:** pada source main yang ditinjau, POST /api/auth/register mengembalikan HTTP 410 dan menonaktifkan pendaftaran mandiri. README lama dan changelog memuat instruksi onboarding yang tidak konsisten. Pastikan alur akun pada deployment bersama Admin sebelum onboarding. Jangan mengandalkan panduan pendaftaran lama.

## Mahasiswa

1. Login dan periksa profil akademik.
2. Lengkapi minat yang tersedia.
3. Upload KHS.
4. Periksa preview hasil parsing (nama/kode mata kuliah, semester, SKS, nilai, status lulus); koreksi sebelum konfirmasi.
5. Buka rekomendasi dan baca alasan serta validasi prasyarat, mata kuliah wajib, semester, SKS, jadwal, dan kapasitas.
6. Susun draft KRS; draft bukan reservasi kursi.
7. Tinjau lalu ajukan KRS.
8. Pantau keputusan/catatan Dosen PA dan revisi jika diperlukan.
9. Gunakan dokumen resmi/QR hanya setelah diterbitkan.

## Dosen PA

Login dengan akun Dosen PA, buka mahasiswa bimbingan, periksa KHS dan rencana, tinjau prasyarat/SKS/jadwal/kapasitas, kemudian setujui atau minta revisi dengan catatan yang jelas. Pastikan keputusan tersimpan.

## Admin Prodi

Pastikan katalog/kurikulum dan prasyarat mutakhir. Impor roster resmi dengan NIM sebagai teks agar nol di depan tidak hilang. Validasi duplikasi dan konflik identitas. Bagikan kredensial awal hanya melalui kanal pribadi yang disetujui kampus. Periksa kelas, dosen, ruang, semester, jadwal, kapasitas, dan status verifikasi.

## Menjalankan secara lokal

Dokumentasi repo menyediakan Docker Compose: docker compose up --build. Frontend lokal didokumentasikan pada localhost:5173 dan backend/API pada localhost:8000. Baca CourseRecomV2/README.md dan file example environment untuk prasyarat dan konfigurasi aktual.

Production memerlukan PostgreSQL persisten, environment production, seed demo dinonaktifkan, secret kuat, dan HTTPS. Jangan commit file .env atau kredensial.

## Troubleshooting dan privasi

- Gagal login: periksa identitas, status akun dan tautan roster; hubungi Admin.
- KHS salah terbaca: cek kualitas scan/PDF dan koreksi preview.
- Rekomendasi kosong: periksa kelengkapan histori, katalog aktif, prasyarat, minat, dan aturan SKS.
- KRS ditolak: baca alasan validasi terbaru.
- Deployment gratis dapat sleep setelah tidak aktif.
- Jangan tampilkan data mahasiswa, KHS/KRS, password, cookie, token QR, API key, atau connection string pada screenshot/video.
