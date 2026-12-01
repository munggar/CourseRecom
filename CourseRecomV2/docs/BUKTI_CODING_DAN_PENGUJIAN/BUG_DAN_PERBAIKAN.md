# Bug dan Perbaikan — CourseRecom QA 1 Desember 2026

## Status pemeriksaan
Temuan di bawah berasal dari audit source, hasil CI, dan browser smoke pada branch `fix/mandatory-krs-kprs-20261201`. Tidak ada perubahan database production atau deployment.

| ID | Deskripsi | Lokasi | Prioritas | Penyebab / reproduksi | Tindakan | Hasil retest |
|---|---|---|---|---|---|---|
| BUG-CR-001 | Ketidaksesuaian fixture/ekspektasi test KPRS (bukan bug validasi backend) | `backend/tests/test_kprs_workflow.py` | Rendah | Payload test lama hanya berisi kode pengganti dan menghilangkan mata kuliah wajib. API mengembalikan 422 sesuai aturan wajib. | Fixture dan payload valid diperbaiki: mata kuliah wajib tetap dipertahankan; test negatif omission wajib tetap mengharapkan 422. | **SELESAI** — backend suite 124 passed. |
| BUG-CR-002 | Accessible name input Angkatan tidak stabil untuk Playwright | `frontend/src/App.jsx` | Rendah | Browser mencari spinbutton dengan nama tepat “Angkatan”, tetapi input tidak mempunyai nama akses yang stabil. | Tambahkan `aria-label="Angkatan"`. | **SELESAI** — browser E2E smoke lulus. |
| BUG-CR-003 | Kartu mata kuliah wajib masih ditampilkan pada bagian rekomendasi | `frontend/src/App.jsx` | Sedang | UI menampilkan mandatory bucket sebagai kartu rekomendasi, meskipun wajib harus langsung terkunci di Draft KRS. | Kartu wajib dihapus dari bagian rekomendasi; item wajib dinormalisasi/ditambahkan ke draft dan ditandai terkunci. | **MENUNGGU RETEST VISUAL** — lint/build lulus; smoke browser tidak membuka hasil rekomendasi dengan KHS. |

## Aturan KRS/KPRS yang ditegakkan
- Mata kuliah wajib semester target otomatis masuk Draft KRS, tidak dapat dihapus/diganti, dan tetap dihitung dalam total SKS.
- Mata kuliah wajib tidak tampil di hasil rekomendasi.
- Rekomendasi hanya berisi mata kuliah nonwajib yang lolos aturan akademik dan tetap memakai hybrid recommender yang sudah ada.
- KPRS harus mempertahankan mata kuliah wajib yang sudah ada pada KRS approved.
- Penolakan HTTP 422 akibat penghilangan mata kuliah wajib adalah perilaku yang benar.

## Bukti test
- Backend: 124 passed, 22 warnings.
- Frontend lint/build: lulus.
- Browser smoke Playwright Chromium: lulus.
- PostgreSQL nyata, OCR, responsive mobile/tablet, alur production pascalogin, dan visual rekomendasi/draft belum dibuktikan.

Tidak ada klaim aplikasi 100% bebas bug.
