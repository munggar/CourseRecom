# CourseRecom Student Onboarding

Pembuatan akun mahasiswa dilakukan oleh Admin Prodi. Tidak ada pendaftaran akun mandiri atau kode undangan.

## Pembuatan akun mahasiswa

1. Admin mengimpor roster resmi Excel/CSV dengan kolom NIM, nama lengkap, program studi, dan angkatan.
2. Untuk NIM yang belum memiliki akun, sistem membuat akun mahasiswa dengan password awal yang sama: `uhamka123`.
3. File kredensial yang diunduh Admin memuat NIM, username, dan password awal. Bagikan password kepada mahasiswa secara pribadi.
4. Jika akun lama dengan NIM yang sama sudah ada, sistem mencocokkan nama, program studi, dan angkatan. Akun yang cocok ditautkan tanpa mengubah password atau membuat akun duplikat. Konflik identitas menghentikan impor untuk pemeriksaan Admin.

## Saran mengganti password

Saat mahasiswa login menggunakan password awal `uhamka123`, CourseRecom menampilkan modal saran untuk mengganti password pribadi. Modal ini **tidak wajib**: mahasiswa dapat memilih **Nanti** dan tetap menggunakan aplikasi seperti biasa. Saran akan muncul lagi pada login berikutnya selama password akun masih sama dengan password awal.

## Lupa password

1. Mahasiswa membuka **Lupa Password** di halaman login.
2. Jika masih mengingat password saat ini, mahasiswa memasukkan NIM dan password tersebut.
3. Jika lupa password, mahasiswa menghubungi Admin Prodi. Admin memverifikasi identitas di luar aplikasi lalu menggunakan fitur **Reset password** untuk menghasilkan password sementara satu kali.
4. Mahasiswa memasukkan NIM, password sementara dari Admin, password baru, dan konfirmasi password baru.
5. Backend memverifikasi password lama/sementara, menyimpan hash password baru, menaikkan versi token untuk mencabut sesi lama, dan mencatat audit. Password sementara tidak berlaku lagi setelah perubahan berhasil.

Endpoint pemulihan dibatasi dengan rate limiter dan respons tidak boleh disimpan cache. Tidak ada email/SMS pemulihan karena aplikasi belum memiliki kanal pemulihan terverifikasi.

## Legacy account continuity

Migration `20261207_08` membuat tautan roster untuk akun mahasiswa CourseRecom lama yang aktif dan memiliki NIM, nama, program studi, serta angkatan yang lengkap dan valid. Password hash dan versi token akun lama tidak diubah. Baris roster yang konflik atau data tidak lengkap dibiarkan untuk ditinjau Admin.

Backfill ini menjaga kesinambungan akun CourseRecom yang telah ada; ini bukan verifikasi independen ke SIAKAD/CONNECT UHAMKA. Roster resmi yang diimpor Admin tetap menjadi sumber identitas yang berwenang.

## Catatan operasional

- Impor harus menggunakan data roster yang diperoleh Admin dari sumber resmi/berwenang.
- NIM diperlakukan sebagai string agar nol di depan tidak hilang.
- Jangan menyimpan atau membagikan file kredensial di repositori atau grup publik.
- Password `uhamka123` adalah password awal bersama. Karena mudah ditebak dan sama untuk semua akun baru, distribusikan kredensial dengan hati-hati dan anjurkan mahasiswa menggantinya.
- Admin reset password hanya setelah verifikasi identitas di luar aplikasi.
