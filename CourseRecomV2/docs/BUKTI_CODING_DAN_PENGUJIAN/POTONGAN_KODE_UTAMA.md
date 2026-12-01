# Potongan Kode Utama

Potongan berikut dipilih karena membuktikan titik implementasi utama, bukan sebagai penggantian seluruh source code.

## Double-Submit pada UI

File: `frontend/src/App.jsx`, fungsi `submitStudyPlan`.

```jsx
if (studyPlanSubmissionRef.current) return;
studyPlanSubmissionRef.current = true;
setStudyPlanBusy(true);

const plan = await apiRequest('/mahasiswa/rencana-studi', {
  method: 'POST',
  body: JSON.stringify({ course_codes: draftCourses.map((course) => course.code) }),
});
```

Fungsi menahan submit kedua pada satu instance React dan mengirim kode mata kuliah ke backend.

## Pemisahan MK Wajib dan Rekomendasi Pilihan

File: `backend/app/services/recommendation.py`, fungsi `build_recommendation_result`.

```python
if mandatory:
    if not already_passed:
        mandatory_courses.append(item)
elif blocks:
    rejected.append(item)
else:
    recommendations.append(item)
```

Setiap mata kuliah hanya masuk ke kewajiban, kandidat pilihan layak, atau kandidat pilihan ditolak. Skor tetap dihitung oleh model yang ada.

## Validasi KRS dan Penguncian KPRS

File: `backend/app/services/academic.py` dan `backend/app/api/routes/mahasiswa.py`.

```python
missing_mandatory = sorted(mandatory_codes - set(codes))
if missing_mandatory:
    raise ValueError('Mata kuliah wajib harus tetap ada di KRS: ' + ', '.join(missing_mandatory))

locked_codes = {
    str(item.get('code', '')).strip().upper()
    for item in before
    if is_mandatory_course(item)
}
missing_locked = sorted(locked_codes - set(codes))
if missing_locked:
    raise HTTPException(status_code=422, detail='Mata kuliah wajib pada KRS approved tidak dapat dihilangkan atau diganti: ' + ', '.join(missing_locked))
```

Validasi server melindungi pengajuan meskipun UI dilewati. Pemilihan KPRS di frontend mengirimkan kode wajib dari KRS approved bersama pilihan yang dapat diubah.

## Kuota SKS

File yang sama, dalam `submit_study_plan`.

```python
kuota_sks = get_sks_quota(current_user.ipk)
if sum(course['sks'] for course in courses) > kuota_sks:
    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail=f'Total SKS melebihi batas maksimum ({kuota_sks} SKS).',
    )
```

## Penyimpanan dan Penanganan IntegrityError

File yang sama.

```python
plan = StudyPlan(
    student_id=current_user.id,
    semester=result['target_semester'],
    courses_json=json.dumps(courses, ensure_ascii=False),
    status='pending',
    advisor_note='',
    created_at=now,
    updated_at=now,
)
db.add(plan)
try:
    db.commit()
except IntegrityError as exc:
    db.rollback()
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail='Rencana studi masih menunggu review dosen PA.',
    ) from exc
```

## Partial Unique Index Database

File: `backend/app/models.py`, model `StudyPlan`.

```python
__table_args__ = (
    Index(
        'uq_study_plans_one_pending_per_student',
        'student_id',
        unique=True,
        sqlite_where=text("status = 'pending'"),
        postgresql_where=text("status = 'pending'"),
    ),
)
```

Index hanya satu pending per mahasiswa tanpa melarang beberapa rencana lama yang tidak pending.

## Review Dosen PA

File: `backend/app/api/routes/dosen.py`, fungsi `review_study_plan`.

```python
if plan.status == 'approved':
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail='KRS yang sudah disetujui tidak dapat diubah.',
    )

plan.status = payload.status
plan.advisor_note = payload.advisor_note
plan.reviewer_id = current_user.id
plan.updated_at = datetime.utcnow()
db.commit()
```

## Bukti Pengujian Database

File: `backend/tests/test_database_config.py`.

Test database menguji bahwa hanya satu rencana pending yang dapat ada untuk satu mahasiswa.
