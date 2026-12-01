# Aturan Akademik KRS dan KPRS — CourseRecom

**Tanggal keputusan:** 1 Desember 2026  
**Status:** Aturan produk yang harus ditegakkan oleh frontend dan backend.

## 1. Klasifikasi mata kuliah

CourseRecom memisahkan hasil semester target menjadi tiga kelompok:

- `mandatory_courses`: mata kuliah wajib yang harus masuk ke Draft KRS secara otomatis.
- `recommendations`: mata kuliah nonwajib yang lolos aturan akademik dan diurutkan menggunakan mesin rekomendasi CourseRecom.
- `rejected`: mata kuliah nonwajib yang tidak memenuhi aturan akademik, beserta alasan penolakan.

Mata kuliah yang sudah lulus tidak boleh direkomendasikan ulang. Mata kuliah yang belum lulus mengikuti aturan pengulangan pada Semester Antara yang sudah didokumentasikan.

## 2. Mata kuliah wajib

Mata kuliah yang ditandai wajib pada kategori atau deskripsi katalog untuk semester target:

1. Otomatis dimasukkan ke Draft KRS mahasiswa.
2. Tidak ditampilkan sebagai kartu rekomendasi.
3. Tidak dapat dihapus atau diganti oleh mahasiswa.
4. Tetap diperhitungkan dalam total SKS dan batas kuota.
5. Harus ikut pada payload pengajuan KRS.
6. Tidak boleh dihilangkan pada KPRS.
7. Tidak boleh ditandai ditolak secara manual oleh dosen PA.

Klasifikasi wajib menggunakan fungsi backend `is_mandatory_course()` dan harus konsisten dengan data kursus yang diserialisasi ke frontend.

Jika mata kuliah wajib memiliki prasyarat atau ketentuan akademik yang belum terpenuhi, sistem tetap mempertahankannya sebagai item wajib dan tidak mengubahnya menjadi rekomendasi pilihan. Backend harus menolak pengajuan KRS/KPRS dengan alasan validasi yang jelas. Aturan wajib tidak boleh digunakan untuk melewati prasyarat atau batas SKS.

## 3. Rekomendasi mata kuliah nonwajib

Daftar rekomendasi hanya berisi mata kuliah nonwajib yang:

- Ditawarkan pada semester target.
- Belum pernah dinyatakan lulus oleh mahasiswa.
- Memenuhi prasyarat dan ketentuan akademik.
- Tidak melampaui batas SKS ketika dipilih bersama mata kuliah wajib.
- Tidak ditolak oleh umpan balik dosen PA yang masih berlaku.

Urutan dan skor berasal dari mesin rekomendasi hybrid yang sudah ada, yang menggunakan sinyal collaborative filtering/kemiripan mahasiswa dan content-based scoring. Jika cohort pembanding tidak memadai, sistem memakai fallback content-based yang tersedia dan harus menampilkan mode tersebut dengan jujur. Skor tidak boleh dibuat statis atau direkayasa.

## 4. Draft KRS dan pengajuan

Frontend menggabungkan mata kuliah wajib dari respons server ke Draft KRS, menghindari duplikasi, dan menandainya sebagai terkunci. Penambahan mata kuliah pilihan tetap menghitung SKS seluruh draft.

Backend tidak mempercayai draft browser sebagai sumber aturan. Endpoint pengajuan KRS menghitung ulang rekomendasi dan memvalidasi bahwa semua mata kuliah wajib semester target disertakan, bersama prasyarat, semester, kuota, kelas, jadwal, dan kapasitas.

## 5. KPRS

KPRS hanya dapat mengubah mata kuliah nonwajib. Daftar wajib dari KRS approved harus tetap ada pada hasil perubahan.

Alur KPRS:

1. Mahasiswa memilih KRS berstatus approved.
2. Sistem menampilkan mata kuliah wajib sebagai item terkunci.
3. Mahasiswa menyusun daftar mata kuliah nonwajib setelah perubahan dan mengisi alasan.
4. Frontend menggabungkan daftar nonwajib dengan mata kuliah wajib dari KRS approved.
5. Backend membandingkan isi KRS asal, mempertahankan seluruh mata kuliah wajib yang sudah ada, dan menjalankan ulang validasi akademik serta kapasitas.
6. Dosen PA memeriksa dan menyetujui atau menolak pengajuan.
7. Saat persetujuan, backend memeriksa ulang bahwa KRS asal tidak berubah dan mata kuliah wajib tetap disertakan.
8. Before/after, alasan, reviewer, status, serta audit trail disimpan.

Permintaan yang menghilangkan atau mengganti mata kuliah wajib ditolak dengan HTTP 422. Kegagalan KPRS karena pelanggaran aturan wajib merupakan penolakan yang diharapkan, bukan keberhasilan yang harus dipaksa menjadi HTTP 201.

## 6. Pengujian regresi minimum

- KRS yang menghilangkan mata kuliah wajib ditolak.
- KRS berisi seluruh mata kuliah wajib dan pilihan valid dapat diajukan.
- Mata kuliah wajib dengan prasyarat belum terpenuhi tetap berada pada bucket wajib, tetapi pengajuan ditolak dengan alasan.
- KPRS tanpa mata kuliah wajib ditolak.
- KPRS yang mempertahankan mata kuliah wajib dan mengubah pilihan valid dapat diajukan.
- Persetujuan KPRS memperbarui KRS tanpa menghilangkan mata kuliah wajib.
- Pembatalan KPRS melepaskan reservasi kapasitas dan tidak mengubah KRS approved asal.
- Draft browser menormalkan kembali item wajib setelah pemulihan sesi/refresh dan tidak menggandakannya.

## 7. Batasan operasional

Perubahan aturan dan kode dikerjakan pada branch kerja. Jangan mengubah database production, merge ke `main`, atau deploy Render sebelum regression test dan pemeriksaan CI lulus. Koneksi PostgreSQL production, browser E2E, dan OCR end-to-end harus diverifikasi pada environment yang aman dan terpisah.
