# CourseRecom Student Onboarding

CourseRecom supports two roster-controlled onboarding routes. Both rely on Admin-imported records; NIM format alone is never evidence that a person is eligible.

## Regular student

1. An Admin imports NIM, full name, program and angkatan with mode `admin_created`.
2. The backend validates the workbook atomically and creates a mahasiswa account only when no account exists.
3. A random initial password is returned once to the Admin in a no-store response for secure handoff.
4. Re-import checks identity and the existing roster link. It never rotates an existing account's password. If an existing unlinked account matches the imported NIM, normalized name, program and angkatan, the roster is linked to it; mismatches stop the import for Admin review.

## Lanjut studi student

1. An Admin imports the same identity fields with mode `self_registration`.
2. The backend creates an eligibility record only, with `student_type=continuing_study`, `academic_status=eligible`, and no linked account.
3. The student uses **Daftar mahasiswa lanjut studi** and submits NIM, full name, program, angkatan, interest and a new password.
4. The backend exact-matches NIM, normalizes whitespace/case for name, canonicalizes program name, matches angkatan and checks eligibility/active/unregistered state.
5. In one transaction it creates a mahasiswa account and consumes eligibility. A unique NIM and one-to-one roster link prevent duplicate accounts; concurrent attempts fail closed.

## Legacy account continuity

Migration `20261207_08` creates roster links for pre-existing, active CourseRecom mahasiswa accounts when NIM, full name, program study and four-digit angkatan are all present and structurally valid. If an existing roster row with the same NIM exists, it is linked only when it is active, unclaimed and its identity matches; the migration never reactivates an inactive row or overwrites a conflicting identity.

This is a continuity bridge for accounts already present in CourseRecom before roster enforcement. It preserves the existing password hash and token version, creates no second user account, and labels the row `legacy_migration`. It does **not** independently verify the account against UHAMKA SIAKAD/CONNECT. An Admin-imported official roster remains the authoritative identity source. Accounts with incomplete profiles or mismatched roster data remain unlinked and require Admin review/import from authorized source data.

## Roster import fields

Required workbook columns: `NIM`, `Nama Lengkap`, `Program Studi`, `Angkatan`. The NIM remains a string and is matched exactly. Use the Admin UI mode selector for regular account creation or lanjut studi eligibility import.

## Operational notes

- The current backend has no authorized public UHAMKA identity API integration. Admin import is the validation source until the university documents and authorizes an API.
- Admin should import from an authorized official roster and handle initial passwords privately.
- Existing roster entries migrate as regular/Admin-imported. Linked entries backfill `verified_at` from their prior `registered_at` timestamp.
- Admin password recovery remains an explicit, audited operation after out-of-band identity verification.
