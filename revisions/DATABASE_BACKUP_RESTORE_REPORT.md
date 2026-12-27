# Protokol dan hasil backup-restore PostgreSQL

## Status eksekusi

**BLOCKED — runtime PostgreSQL lokal tidak tersedia.** Pada host revisi ini `docker` tidak dikenali dan `psql`, `pg_dump`, serta `pg_restore` tidak ditemukan di PATH. Tidak ada koneksi database produksi yang digunakan, backup tidak dibuat, dan tidak ada restore/destructive operation yang dijalankan.

## Lingkungan yang diperiksa

- `render.yaml` menjalankan API dengan `DATABASE_URL` dari environment dan health check `/api/health`.
- `docker-compose.yml` mendefinisikan PostgreSQL 16 lokal dengan named volume `pgdata`.
- Backend memakai Alembic untuk migrasi dan menyimpan KHS/KRS sebagai BLOB database. Backup harus mencakup tabel dokumen, bukan hanya metadata.
- Tes migrasi yang tersedia berjalan pada SQLite; hasilnya bukan bukti backup/restore PostgreSQL.

## Prosedur aman yang belum dijalankan

Jalankan hanya pada container/instance PostgreSQL terisolasi dengan data sintetis. Gunakan nama database uji baru untuk restore, bukan database produksi.

```powershell
# 1. Jalankan PostgreSQL uji terisolasi, tanpa volume produksi.
docker run --rm -d --name courserecom-pg-qa `
  -e POSTGRES_DB=courserecom_qa `
  -e POSTGRES_USER=qa_user `
  -e POSTGRES_PASSWORD=<temporary-test-password> `
  -p 127.0.0.1:55432:5432 postgres:16-alpine

# 2. Tunggu pg_isready, lalu gunakan URL QA saja.
$env:DATABASE_URL = 'postgresql+psycopg://qa_user:<temporary-test-password>@127.0.0.1:55432/courserecom_qa'
Set-Location CourseRecomV2/backend
python -m alembic upgrade head
python -m pytest -q

# 3. Backup custom-format dan catat checksum file backup.
pg_dump --format=custom --no-owner --file=....evisionsevidencedatabasecourserecom-qa.dump $env:DATABASE_URL
Get-FileHash ..\..\revisions\evidence\database\courserecom-qa.dump -Algorithm SHA256

# 4. Buat database QA kedua, restore, lalu arahkan aplikasi ke database itu.
createdb -h 127.0.0.1 -p 55432 -U qa_user courserecom_qa_restore
pg_restore --exit-on-error --no-owner --dbname=postgresql://qa_user:<temporary-test-password>@127.0.0.1:55432/courserecom_qa_restore ..\..\revisions\evidence\database\courserecom-qa.dump
```

Sesudah restore, catat jumlah record per tabel, jalankan pemeriksaan orphan foreign key, verifikasi konten/ukuran/hash BLOB sintetis, jalankan `alembic current`, lalu mulai API dengan URL database restore dan uji health, login sintetis, serta RBAC. Simpan log aktual dan checksum backup. Hentikan container QA setelah bukti disimpan.

## Hasil aktual dan kekurangan

| Pemeriksaan | Hasil aktual |
|---|---|
| Backup PostgreSQL | BLOCKED: `docker` dan `pg_dump` tidak tersedia. |
| Restore PostgreSQL | BLOCKED: `docker`, `createdb`, dan `pg_restore` tidak tersedia. |
| Jumlah record setelah restore | Belum diukur. |
| Foreign key dan validitas BLOB | Belum diuji pada PostgreSQL. |
| Migrasi Alembic dan koneksi aplikasi setelah restore | Hanya migrasi SQLite tercakup suite; PostgreSQL belum dibuktikan. |
| Login dan RBAC setelah restore | Belum diuji pada PostgreSQL. |

Jangan menandai bagian ini selesai sampai protokol di atas dijalankan oleh operator pada lingkungan QA/staging yang tersedia.
