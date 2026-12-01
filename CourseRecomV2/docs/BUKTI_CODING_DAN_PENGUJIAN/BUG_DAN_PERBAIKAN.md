# Bug dan Perbaikan CourseRecom

## BUG-CR-001 — Fixture menghapus mata kuliah wajib pada KPRS

- **Status:** Selesai; bukan bug validasi produk.
- **Aturan:** MK wajib dalam kurikulum semester harus tetap ada. Backend mengembalikan HTTP 422 jika pengajuan KPRS menghilangkan atau menggantinya.
- **Akar penyebab test:** Fixture lama memberi kategori `Wajib` pada MK pengganti dan mengirim hanya kode MK pengganti. KRS approved berisi MK wajib lain. Test mengharapkan 201 untuk payload yang memang melanggar aturan.
- **Perbaikan:** Fixture sekarang memiliki MK wajib, MK pilihan awal, dan MK pilihan pengganti. Test valid mengirim MK wajib bersama pilihan baru; skenario kehilangan dan penggantian wajib tetap mengharapkan 422.
- **Perubahan produk terkait:** hasil rekomendasi server memisahkan `mandatory_courses`, `recommendations` nonwajib yang lolos, dan `rejected`; validator KRS/KPRS mengharuskan kewajiban. UI draft mengunci MK wajib dan UI KPRS hanya mengubah pilihan.
- **Retest:** backend compile lulus, full pytest 74 passed; frontend lint dan build lulus. KPRS test memeriksa prasyarat, kuota/kapasitas, pembatalan, review PA, KRS tetap, dan audit.

## Batas verifikasi yang masih terbuka

- Browser E2E terautentikasi dan responsivitas desktop/tablet/mobile belum dijalankan.
- PostgreSQL staging/migrasi dan OCR Poppler/Tesseract dalam Docker belum diuji.
- Deployment dan database production tidak diubah.

## Kebijakan pelaporan

BUG-CR-001 tidak dihitung sebagai bug runtime. Validasi 422 pada payload yang menghilangkan MK wajib adalah perilaku yang diharapkan dan dipertahankan.
