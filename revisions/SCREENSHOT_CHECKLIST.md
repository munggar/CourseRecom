# Checklist 18 screenshot aplikasi

Checklist lama yang tersedia memuat kategori umum, bukan daftar resmi 18 gambar. Daftar ini memetakan 18 sasaran pada prompt revisi. Gambar yang ada di `evidence/screenshots` dibuat pada aplikasi lokal yang benar-benar berjalan dengan SQLite terisolasi dan data pengguna sintetis. Timestamp, peran, dan versi kerja tercatat pada `manifest.csv`. Gambar tersebut bukan tangkapan production atau bukti UAT manusia.

| No. | Sasaran | Bukti aktual | Status | Catatan |
|---:|---|---|---|---|
| 1 | Login | `01_login.png` | DONE | Halaman aplikasi saat Playwright berjalan. |
| 2 | Dashboard mahasiswa | `02_dashboard_mahasiswa.png` | DONE | Akun dan data sintetis. |
| 3 | Profil mahasiswa | `03_profil_mahasiswa.png` | DONE | Tampilan profil lokal. |
| 4 | Pemilihan peminatan | `04_peminatan_mahasiswa.png` | DONE | Tampilan minat/peminatan lokal. |
| 5 | Upload KHS | `05_upload_khs.png` | DONE | Form unggah. |
| 6 | Pratinjau pembacaan KHS | `06_pratinjau_khs.png` | DONE | KHS sintetis semester 1–4 sebelum konfirmasi. |
| 7 | Konfirmasi KHS | `07_khs_terkonfirmasi.png` | DONE | Setelah permintaan konfirmasi berhasil. |
| 8 | Katalog mata kuliah | `08_katalog_kurikulum.png` | DONE | Tampilan 8 semester. |
| 9 | Rekomendasi | `09_rekomendasi_mata_kuliah.png` | DONE | Semester 5 dengan konfigurasi bawaan. |
| 10 | Alasan rekomendasi | `10_alasan_dan_validasi_rekomendasi.png` | DONE | Tampilan alasan/validasi pada rekomendasi. |
| 11 | Pemilihan kelas paralel | `11_pemilihan_kelas_paralel.png` | DONE | Kelas sintetis yang dipilih. |
| 12 | Draf KRS | `12_draf_krs_tersimpan.png` | DONE | Draf tersimpan otomatis. |
| 13 | Pengajuan KRS | `13_pengajuan_krs.png` | DONE | Status pending pada alur E2E. |
| 14 | Dashboard PA | `14_dashboard_dosen_pa.png` | DONE | Akun dosen sintetis. |
| 15 | Persetujuan/revisi PA | `15_persetujuan_krs_oleh_dosen_pa.png` | DONE | KRS disetujui pada alur otomatis. Revisi PA belum di-screenshot. |
| 16 | KPRS | `16_kprs_setelah_persetujuan_krs.png` | DONE | Form KPRS setelah persetujuan; submission KPRS bukan bagian dari E2E ini. |
| 17 | Dashboard Admin | `17_dashboard_admin.png` | DONE | Akun admin sintetis. |
| 18 | Manajemen kelas dan jadwal | `18_kelas_dan_jadwal_admin.png` | DONE | Tampilan admin lokal. |

## Pengambilan manual sebelum pengumpulan

1. Cocokkan sasaran 18 gambar ini dengan checklist resmi penilai jika tersedia.
2. UAT manusia dan bukti keputusan revisi PA/KPRS tetap perlu dilakukan oleh kelompok.
3. Jangan mengganti bukti lokal dengan tangkapan production tanpa mengubah metadata environment.
4. Jangan tampilkan data mahasiswa asli, password, token, cookie, secret, atau URL privat.
