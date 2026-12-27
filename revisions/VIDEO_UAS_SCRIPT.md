# Naskah video UAS CourseRecom

**Durasi sasaran:** 7–10 menit. **Status:** naskah untuk direkam; video belum direkam. Rekam dari lingkungan demo lokal/terisolasi dengan akun sintetis. Jangan tampilkan kredensial, data mahasiswa asli, token, atau rahasia konfigurasi.

## Pembuka (0:00–0:40)

**Narasi:** “Kami Kelompok 2 CourseRecom: Munggar Fajar Muharram, Adil Muslim Saputra, dan Arifan Fadli. CourseRecom membantu mahasiswa menyusun rencana studi melalui data KHS, aturan kurikulum, rekomendasi mata kuliah, dan proses persetujuan dosen PA. Demo ini memakai data sintetis.”

## Masalah dan tujuan (0:40–1:30)

Terangkan masalah pemilihan mata kuliah dan pemeriksaan aturan akademik yang perlu konsisten. Perkenalkan peran mahasiswa, dosen PA, dan Admin secara singkat.

## Alur mahasiswa (1:30–4:20)

Login sebagai mahasiswa sintetis; tunjukkan profil/peminatan, upload PDF KHS, pratinjau dan koreksi, lalu konfirmasi. Tampilkan kurikulum dan rekomendasi, alasan/prasyarat, pilihan kelas, SKS, draf KRS, dan pengajuan ke PA. Sebut semester 1–4 hanya MK wajib; pilihan enrichment dan peminatan mengikuti semester yang tersedia pada katalog.

## Alur dosen PA (4:20–5:40)

Masuk sebagai PA sintetis; buka bimbingan, periksa mata kuliah dan alasan rekomendasi, lalu setujui KRS. Tunjukkan status mahasiswa berubah dan PDF KRS resmi yang dapat diunduh. Jangan menyatakan revisi setelah persetujuan telah UAT bila alur itu tidak diperagakan dan diverifikasi.

## Alur Admin (5:40–6:50)

Tunjukkan halaman katalog/kelas/jadwal, validasi format impor roster, serta respons terhadap duplikasi menggunakan workbook sintetis. Hindari menampilkan kata sandi sementara.

## Arsitektur dan verifikasi (6:50–8:20)

Ringkas frontend React, backend FastAPI, PostgreSQL untuk deployment, SQLite untuk pengujian terisolasi, endpoint API, dan pemisahan peran. Laporkan hasil aktual: 154 tes backend lulus, 8 tes frontend lulus, lint tanpa error dengan 5 peringatan, build berhasil, dan browser smoke E2E lulus. Tegaskan bahwa tes otomatis bukan UAT manusia dan backup/restore PostgreSQL belum diverifikasi.

## Penutup (8:20–8:50)

Sebut manfaat CourseRecom, batas validasi yang masih menunggu UAT/keputusan akademik, lalu tutup dengan nama anggota Kelompok 2.
