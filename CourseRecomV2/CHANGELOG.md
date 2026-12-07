# Changelog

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
