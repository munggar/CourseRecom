# Laporan E2E otomatis CourseRecom

## Status

**LULUS untuk skenario browser yang tercantum di bawah**, dijalankan 27 Desember 2026 pada aplikasi lokal dengan SQLite terisolasi dan akun/data sintetis. Ini bukan UAT mahasiswa, dosen, atau admin, dan bukan pemeriksaan database PostgreSQL production.

## Alur yang benar-benar dijalankan

- Halaman login, akses berdasarkan role, dashboard, profil mahasiswa, dan peminatan STI.
- Pembuatan data sintetis, roster Admin, impor, pemeriksaan duplikasi, impor ulang, dan reset data uji.
- Upload PDF KHS, ekstraksi/pratinjau, konfirmasi KHS, serta pemakaian nilai untuk progres akademik.
- Visibilitas kurikulum lintas semester, enam mata kuliah inti wajib pada semester 5 dengan total 13 SKS pada konfigurasi bawaan, rekomendasi, alasan, prasyarat, dan pemilihan kelas.
- Simpan draf KRS, ajukan ke PA, tampilkan dashboard PA, setujui KRS, dan unduh PDF resmi KRS.
- Tampilan waktu WIB, navigasi/role, health endpoint, serta indikator aktivitas jaringan saat respons API sengaja ditahan.

Hasil runner: `STI semester visibility, KHS 1-4, six mandatory semester-five courses (13 SKS), PA review in WIB and official KRS PDF passed.` E2E browser smoke checks passed.

## Bukti visual

Delapan belas PNG dan `manifest.csv` disimpan pada `evidence/screenshots/`. Screenshot 15 diambil setelah persetujuan PA. Metadata menyebut lingkungan lokal terisolasi, role, waktu, dan basis commit.

## Yang belum dicakup E2E

- PA meminta revisi terhadap KRS yang sudah disetujui, pemberitahuan ke mahasiswa, dan siklus edit/resubmit penuh.
- Pengajuan/batal KPRS dan pemulihan kapasitas secara end-to-end.
- Mutasi kelas/jadwal/kapasitas oleh Admin lengkap dengan benturan ruangan/dosen.
- Cadangan-pemulihan PostgreSQL, perilaku Render production, serta UAT manusia.

Item tersebut ada di checklist UAT dan tidak ditandai lulus otomatis.
