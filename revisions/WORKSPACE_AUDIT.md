# Audit workspace revisi final CourseRecom

Tanggal audit: 27 Desember 2026 15:18 WIB
Basis Git saat audit dimulai: `main` pada `4334efb` (`Enforce thesis eligibility and show network loading (#49)`). Branch revisi kemudian di-rebase pada `origin/main` `87be8e7` sebelum verifikasi akhir.

## Ringkasan inventaris

Repository memuat aplikasi FastAPI dan React, migrasi Alembic, data katalog STI, tes backend/frontend, Playwright smoke test, konfigurasi Docker/Render, dokumentasi proyek, paket pengumpulan, serta bahan scoping review. Setelah branch diperbarui dengan `origin/main`, suite akhir memiliki 154 tes backend, 8 tes frontend, dan satu alur Playwright terotomasi yang berjalan pada SQLite terisolasi.

Workspace juga memuat perubahan lokal dan berkas yang tidak dilacak sebelum audit ini: beberapa README paket pengumpulan, workbook admin, dokumen tugas, rangka presentasi, serta folder `research_scoping_review`. Berkas tersebut tidak dihapus atau dimasukkan ke commit tanpa pemeriksaan terpisah.

## Bukti yang ditemukan

| Area | Temuan audit | Sumber yang diperiksa |
|---|---|---|
| QC | `CourseRecomV2/AUDIT_REPORT_FINAL.md` dan `.json` adalah audit versi 5 November 2026 dengan 32 bug dan temuan tambahan. `docs/RETEST_FORM_PENGUJIAN.md` merujuk formulir 7 Desember. Keduanya bukan penilaian 83/100 tanggal 27 Desember yang disebut prompt. | Audit final, retest form, daftar bug dan laporan hasil tes |
| Kurikulum | Excel Admin saat ini menandai dua MK Bahasa Jepang `Pengayaan / Bahasa` dan `Wajib Semester 5`. Aturan backend/frontend aktif sebelumnya mendahulukan tipe pilihan, sehingga hanya enam MK inti/13 SKS yang terkunci. | `DATA MK UNTUK-ADMIN COURSE RECOM.xlsx`, CSV migrasi, recommendation service, utility akademik, tes dan E2E |
| PDF KHS | Endpoint upload memaketkan satu PDF dengan prefiks panjang 8 byte, sedangkan endpoint unduh mengembalikan BLOB tersebut. Ini membuat byte hasil unduh tidak identik. | `backend/app/api/routes/mahasiswa.py`, tes workflow KHS |
| Panduan | Panduan menyebut Pengayaan dapat diambil semester 3/5/7. Aturan aplikasi mengecualikan semester 1–4 dan hanya mengizinkan semester target 5–8; katalog tetap menentukan semester penawaran tiap mata kuliah. | `frontend/src/data/guideSections.js`, service recommendation, README |
| Retensi KHS | README menyatakan berkas asli tidak disimpan, padahal KHS disimpan pada BLOB. Hanya dokumen pending yang dapat dibuang mahasiswa; penghapusan otomatis dan masa retensi formal tidak ditemukan. | Route KHS, model `KhsDocument`, README dan pemeriksaan teknis |
| Skripsi | Jalur negatif ada. Cabang tes setelah `break` membuat kasus Skripsi positif tidak pernah tercapai. Tes baru menyiapkan KHS semester 7, 108+ SKS lulus, IPK 2,75, PK, dan verifikasi proposal sebelum memvalidasi pemilihan 6 SKS. | `backend/tests/test_sti_curriculum.py`, recommendation dan validation service |
| Review literatur | Log pencarian formal tidak memiliki hitungan yang diverifikasi. Log screening formal kosong, dan 31 kandidat diidentifikasi sebagai discovery lama yang belum disaring. Angka PRISMA belum dapat ditetapkan. | `research_scoping_review/SEARCH_EXECUTION_PACKAGE` dan `BLOCKERS_AND_REQUIRED_INPUTS.md` |
| UAT dan screenshot | Tidak ada bukti UAT manusia yang selesai maupun 18 screenshot penilaian pada repository saat audit dimulai. Tersedia checklist screenshot lama, tetapi tidak berisi bukti gambar. | Paket pengumpulan, checklist, folder proyek |
| Database | `render.yaml` memakai PostgreSQL eksternal. Compose lokal memiliki PostgreSQL 16, namun Docker, `psql`, `pg_dump`, dan `pg_restore` tidak tersedia di host audit. Tidak ada backup/restore yang dijalankan. | `render.yaml`, compose, perintah ketersediaan tool |
| Laporan penilaian | Dokumen penilaian 27 Desember dan naskah Word 67 halaman yang dimaksud tidak ditemukan dalam workspace yang diinventarisasi. `Laporan_Tugas_Pertemuan_12_CourseRecom_Kelompok_2.docx` tidak diasumsikan sebagai naskah 67 halaman. | Daftar file workspace |
| Requirement FR | Repository tidak berisi daftar ID kebutuhan fungsional atau Lampiran B laporan akhir yang dapat dicocokkan. UAT yang disiapkan memakai nama fungsi dan menandai pemetaan ID resmi sebagai input yang dibutuhkan. | Pencarian `FR-*`, dokumentasi dan paket pengumpulan |

## Batas audit

Penilaian ulang lengkap, sumber asli 12 temuan, naskah final 67 halaman, keputusan tertulis Prodi tentang dua MK Jepang, ekspor pencarian database, hasil screening independen, dan hasil UAT manusia tidak tersedia. Status untuk hal-hal ini tetap blocked atau menunggu input. Tidak ada nilai, keputusan reviewer, atau bukti pengguna yang direka.
