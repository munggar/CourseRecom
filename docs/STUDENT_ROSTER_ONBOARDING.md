# Impor akun mahasiswa CourseRecom

Admin Prodi membuat akun melalui **Impor & Akun Mahasiswa**. Pendaftaran mandiri ditutup. Permintaan ke `POST /api/auth/register` menerima HTTP 410.

## Persiapan dan impor

1. Ambil daftar mahasiswa dari sumber resmi program studi. CourseRecom belum terhubung langsung ke SIAKAD atau SSO kampus.
2. Unduh template dari menu impor. Isi NIM sebagai teks agar nol di depan tetap utuh, Nama Lengkap, Program Studi dan Angkatan. Gunakan Excel `.xlsx` atau CSV UTF-8.
3. Pilih **Validasi & buat akun**. Periksa dan selesaikan konflik identitas sebelum mengulang impor. Jika validasi gagal, seluruh batch dibatalkan.
4. Unduh kredensial awal untuk akun yang baru dibuat. Sampaikan secara pribadi. Impor ulang baris yang cocok mempertahankan akun beserta passwordnya.
5. Tetapkan Dosen PA di Dashboard. Periksa periode KRS, kurikulum, prasyarat, kelas, ruang, dan kapasitas.

Di produksi, mahasiswa hanya dapat masuk dengan roster aktif yang sudah diverifikasi melalui impor Admin. Tautan dari migrasi lama memerlukan pencocokan melalui impor resmi. Lihat [alur akun dan pemulihan password](../CourseRecomV2/docs/ONBOARDING_FLOW.md) dan [aturan NIM](../CourseRecomV2/docs/NIM_VALIDATION.md).
