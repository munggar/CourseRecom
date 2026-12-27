# Audit scoping review dan bahan PRISMA-ScR

## Putusan

**NOT READY TO SUBMIT.** Paket ini belum memiliki corpus pencarian formal yang dapat disaring dan dihitung. Angka PRISMA proyek tetap kosong sampai query yang disetujui dijalankan, ekspor asli disimpan, dan keputusan screening dicatat.

## Pemeriksaan workspace

| Bahan | Kondisi yang ditemukan | Implikasi |
|---|---|---|
| Protokol dan strategi | `PROTOCOL_DECISIONS_REQUIRED.md`, `PROTOCOL_LOCK_DRAFT.md`, dan checklist final mencatat keputusan scope/query/reviewer belum disetujui. | Protokol belum dapat dikunci. |
| Log pencarian formal | `PRISMA_FLOW_COUNTS.csv` menandai seluruh 16 tahap `verified=No` dan jumlah kosong. Search log menyatakan beberapa database belum dijalankan; ekspor Scopus/WoS/IEEE/ACM/Garuda tidak ditemukan. | Tidak ada total identification yang dapat direkonsiliasi. Discovery web bukan hasil database formal. |
| Deduplicasi | Berkas keputusan ada tetapi tidak menyediakan corpus formal yang disahkan. | Jumlah duplikat belum dapat dihitung. |
| Title/abstract screening | CSV `SCREENING/title_abstract_screening.csv` dan workbook template tidak memiliki keputusan screening terisi. | Tidak ada jumlah screened/excluded yang valid. |
| Full text | CSV `FULLTEXT/fulltext_eligibility.csv` berisi header saja. | Tidak ada keputusan eligibility final atau alasan eksklusi. |
| Included studies | `INCLUDED_STUDIES/included_studies.csv` berisi header saja. | Jumlah studi included belum diketahui. |
| Pemetaan lama | Audit scoping menyebut 31 kandidat discovery `NOT SCREENED` dan delapan mapping lama tanpa locator konsisten. | Bukan corpus final dan tidak boleh dihitung sebagai studi included. |
| Klaim 1.042 | Tidak ditemukan pada teks/CSV yang diaudit atau nilai sel XLSX yang terbaca. | Tidak ada dasar untuk menafsirkan 1.042 sebagai jumlah records atau studies included. |
| Dua reviewer | Reviewer kedua/adjudicator belum dikonfirmasi; prosedur meminta persetujuan reviewer atau deviation plan. | Screening independen belum terbukti. |
| Novelty dan full-text charting | Review pembanding dan draft matrix tersedia, tetapi kandidat formal belum dinilai dan locator sumber tidak lengkap. | Results, novelty final, dan conclusion berbasis corpus belum dapat ditulis. |

## Status per tahap

1. Records identified: **belum terverifikasi**; raw export tidak ada.
2. Duplicate records removed: **belum terverifikasi**; ledger formal dan bukti duplikasi belum tersedia.
3. Records screened: **belum dilakukan pada corpus formal**.
4. Records excluded: **belum ada keputusan yang dapat dihitung**.
5. Reports sought for retrieval: **belum diketahui**.
6. Reports not retrieved: **belum diketahui**.
7. Full-text reports assessed: **belum ada ledger keputusan final**.
8. Full-text reports excluded: **belum ada alasan eksklusi final yang dapat dihitung**.
9. Studies included in final review: **belum diketahui**.

## Input yang diperlukan peneliti

- Persetujuan PCC, pertanyaan, batas tahun/bahasa/jenis publikasi, sumber formal/suplemen, serta query final dan tanggal pencarian.
- Ekspor asli dari sumber yang disetujui, metadata/abstract, hit count, exported count, timestamp, filters, dan checksum.
- Prosedur dan identitas reviewer yang benar, catatan pilot, resolusi konflik, keputusan title/abstract, keputusan full text dan alasan eksklusi.
- Full text untuk kandidat yang lolos beserta locator halaman/tabel/figure dan data charting yang diperiksa.
- Persetujuan pernyataan author/etika/funding/COI/data, serta target jurnal bila naskah akan dikirim.

Sampai input tersebut tersedia, template log dan matriks tetap kosong. Tidak ada reviewer, tanggal, keputusan, alasan eksklusi, atau angka yang dibuat untuk mengisi kekosongan.
