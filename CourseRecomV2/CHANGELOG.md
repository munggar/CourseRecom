# Changelog

## 2026-12-07 — Admin-managed student accounts and password recovery

- Disable public student self-registration; Admin roster import is the only student account creation path.
- Set the initial password for all newly created student accounts to `uhamka123`.
- Display a non-blocking first-login modal suggesting a personal password change; **Nanti** dismisses the modal without restricting access.
- Add a Lupa Password flow accepting the current password or an Admin-issued temporary password, then save a new password and revoke existing sessions.
- Keep legacy account roster backfill and preserve existing password hashes during migration.

## 2026-12-07 — Legacy student access continuity

- Add migration `20261207_08` to backfill existing active mahasiswa accounts with complete identity data into the roster and link them to their existing account IDs.
- Preserve the student's existing password hash and session version; do not create duplicate users or issue temporary passwords.
- Mark rows as `legacy_migration` / `legacy_existing` so the transition is distinguishable from a fresh official roster import.
- Link active legacy student accounts with a valid NIM even when profile fields are incomplete; use explicit `legacy_needs_review` placeholders so the update does not lock them out.
- Allow Admin's official roster import to repair a linked `legacy_needs_review` profile without rotating its existing password or session version.
- Leave inactive accounts, non-student roles, inactive roster entries, accounts without a usable NIM, and roster rows already linked to another account untouched for Admin review.
- Explicitly document that migration continuity is based on an existing CourseRecom account, not an independent UHAMKA SIAKAD/CONNECT verification.

## 2026-12-07 — Dual onboarding and identity verification

- Restore self-registration for lanjut studi students using Admin-imported eligibility records; registration does not require an invitation code.
- Add explicit roster attributes for mode, student type, eligibility, academic status, verification timestamp and source with migration `20261207_07`.
- Keep regular students on Admin-created accounts. A matching existing account is linked without password changes; identity mismatches stop the import for review.
- Add registration throttling, exact normalized identity matching, one-time eligibility consumption, regression coverage, and the two-path browser scenario.

## 2026-12-07 — Quality and security audit

- Require active roster links for student sessions and distinguish Admin-created regular accounts from eligible lanjut studi self-registration.
- Add login throttling, exact identity matching, production CORS controls, security headers, and disable OpenAPI documentation in production.
- Correct semester-specific mandatory-course detection and specialty matching; align STI choices with Manajemen Sistem Informasi and Kecerdasan Bisnis.
- Add configurable program-interest options, persisted KRS drafts, explicit UTC API timestamps, WIB display formatting, and protected Gemini API-key handling.
- Update the login and account-creation guidance, Excel/KHS checks, frontend unit tests, and browser smoke flow.
- Add an audited, admin-assisted password reset for active roster accounts; reset credentials are shown once and old sessions are invalidated.
