# 02 - Source Code

Source code lengkap tetap berada pada repository GitHub utama: https://github.com/munggar/CourseRecom. Folder ini adalah petunjuk akses dan peta struktur, bukan salinan kedua source.

## Struktur utama

- CourseRecomV2/frontend — React/Vite UI, komponen, aset, stylesheet, service worker.
- CourseRecomV2/backend/app/api/routes — endpoint Admin, autentikasi, Dosen PA, dan Mahasiswa.
- CourseRecomV2/backend/app/services — layanan akademik, katalog, parser KHS, rekomendasi, validasi, kapasitas, jadwal, dan audit.
- CourseRecomV2/backend/app/models.py — model SQLAlchemy.
- CourseRecomV2/backend/alembic — migrasi database.
- CourseRecomV2/backend/tests — pytest.
- CourseRecomV2/e2e — browser smoke dengan Playwright.
- .github/workflows/courserecom-ci.yml — pipeline pemeriksaan.
- scripts/build_submission_zip.py — pembuat arsip source bersih.

## Teknologi

React 19, Vite 8, Python 3.12, FastAPI, SQLAlchemy 2, Pydantic, Alembic, SQLite development, PostgreSQL deployment, Docker, pytest, Playwright.

## Ambil source

1. Buka repository.
2. Pilih Code → Download ZIP, atau clone repository.
3. Extract source ke direktori kerja.
4. Baca README pada CourseRecomV2 untuk konfigurasi development/deployment.
5. Gunakan file .env.example sebagai template. Jangan commit nilai rahasia.

## Menjalankan

Dokumentasi proyek menyediakan Docker Compose: docker compose up --build. Frontend lokal didokumentasikan pada localhost:5173 dan backend/API pada localhost:8000. Periksa README terbaru untuk konfigurasi environment yang sesuai.

## Pemeriksaan

Backend: jalankan pytest dari direktori CourseRecomV2/backend. Frontend: npm ci, npm run lint, npm run build pada CourseRecomV2/frontend. Browser smoke: lihat CourseRecomV2/e2e/run_browser_smoke.py dan workflow.

Jangan sertakan node_modules, virtual environment, build output, database produksi/lokal, .env, secret, password, maupun file kredensial roster dalam paket source.
