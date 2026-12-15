# ERD konseptual CourseRecom

Diagram ini hanya menggambarkan foreign key yang didefinisikan secara eksplisit pada model SQLAlchemy. Ini bukan pengganti inspeksi constraint dan cardinality di skema/migrasi.

```mermaid
erDiagram
    USERS ||--o{ STUDENT_RECORDS : has
    USERS ||--o{ KHS_DOCUMENTS : uploads
    USERS ||--o{ STUDY_PLANS : submits
    USERS ||--o{ RECOMMENDATION_CACHE : receives
    USERS ||--o{ AUDIT_LOGS : acts
    USERS ||--o{ KRS_DOCUMENTS : uploads
    USERS ||--o{ KPRS_REQUESTS : requests
    USERS ||--o{ STUDENT_ROSTER_ENTRIES : linked_to
    USERS ||--o{ ADVISOR_COURSE_FEEDBACK : reviews_or_owns
    USERS ||--o{ COURSE_CLASSES : may_lecture
    USERS ||--o{ LECTURER_DIRECTORY : may_link
    STUDY_PLANS ||--o{ ADVISOR_COURSE_FEEDBACK : receives
    STUDY_PLANS ||--o{ KPRS_REQUESTS : changes
    STUDY_PLANS ||--o| OFFICIAL_KRS_DOCUMENTS : issues
    STUDY_PLANS ||--o{ KRS_DOCUMENTS : attached_to
```

Model juga mendefinisikan tabel COURSES, RECOMMENDATION_MODEL_VERSIONS, ROOMS, dan SYSTEM_SETTINGS. `course_classes.course_code` mengidentifikasi kode mata kuliah, tetapi pada model yang ditinjau tidak didefinisikan sebagai foreign key ke `courses.code`; hubungan tersebut karena itu tidak digambar sebagai relasi FK. Demikian pula `recommendation_cache` tidak memiliki foreign key ke `recommendation_model_versions`.

**Catatan:** database aktual tidak disertakan. Untuk skema authoritative, lihat `CourseRecomV2/backend/app/models.py` dan migrasi pada `CourseRecomV2/backend/alembic/versions`.
