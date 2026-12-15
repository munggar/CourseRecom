# ERD konseptual CourseRecom

Diagram berikut menyederhanakan domain relasional. Ini bukan pengganti pemeriksaan setiap foreign key dan cardinality pada model SQLAlchemy.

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
    STUDY_PLANS ||--o{ ADVISOR_COURSE_FEEDBACK : receives
    STUDY_PLANS ||--o{ KPRS_REQUESTS : changes
    STUDY_PLANS ||--o| OFFICIAL_KRS_DOCUMENTS : issues
    COURSES ||--o{ COURSE_CLASSES : scheduled_as
    USERS ||--o{ LECTURER_DIRECTORY : may_link
    RECOMMENDATION_MODEL_VERSIONS ||--o{ RECOMMENDATION_CACHE : model_version
```

Model juga mendefinisikan tabel ROOM dan SYSTEM_SETTING. Relasi yang tidak eksplisit di model tidak boleh diasumsikan hanya dari diagram konseptual ini.

**Catatan:** file database aktual tidak disertakan. Untuk implementasi dan constraint authoritative, lihat CourseRecomV2/backend/app/models.py serta CourseRecomV2/backend/alembic/versions.
