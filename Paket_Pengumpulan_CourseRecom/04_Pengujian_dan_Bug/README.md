# 04 - Pengujian dan Bug

## CI terbaru yang dapat diverifikasi

Workflow CourseRecom checks pada commit 432d21889d653435ee860e7e940c80b54283dee1, 8 Desember 2026:

| Job | Hasil |
|---|---|
| Backend pytest | 135 passed, 24 warnings |
| Frontend lint | 0 errors, 5 warnings |
| Frontend build | Berhasil; 1.900 modul ditransformasi |
| Browser E2E smoke | Passed |
| Submission package build/inspection | Passed |

Keempat job workflow berstatus success. Run: https://github.com/munggar/CourseRecom/actions/runs/48052613498.

## Interpretasi

Hasil ini membuktikan pipeline pada commit tersebut lulus, bukan seluruh aplikasi bebas bug. Browser smoke merupakan smoke journey dan tidak mencakup seluruh alur multi-role. PostgreSQL production dan backup-restore juga belum terverifikasi. Lima warning frontend serta 24 warning backend tetap harus dicatat.

## Gap dan risiko yang perlu ditutup

- Perluasan browser E2E untuk alur mahasiswa, KHS, rekomendasi, draft/pengajuan KRS, Dosen PA, KPRS, Admin dan error state.
- Pengujian PostgreSQL nyata, TLS, backup dan restore.
- Uji timeout/error layanan eksternal yang relevan.
- Evaluasi Precision@K/Recall@K dengan data independen dan protokol yang sah.
- Penyelarasan panduan pendaftaran dengan endpoint terbaru: POST /api/auth/register saat ini mengembalikan HTTP 410.

Daftar skenario screenshot: Checklist_Screenshot.md. Bukti CI dan log tersedia pada halaman Actions repository.
