# Changelog

## 2026-12-07 — Quality and security audit

- Restrict student accounts to Admin-created roster accounts, require an active roster link for production sessions, and rotate credentials on legacy unverified accounts when an Admin imports the official roster.
- Add login throttling, exact identity matching, production CORS controls, security headers, and disable OpenAPI documentation in production.
- Correct semester-specific mandatory-course detection and specialty matching; align STI choices with Manajemen Sistem Informasi and Kecerdasan Bisnis.
- Add configurable program-interest options, persisted KRS drafts, explicit UTC API timestamps, WIB display formatting, and protected Gemini API-key handling.
- Update the login and account-creation guidance, Excel/KHS checks, frontend unit tests, and browser smoke flow.
- Add an audited, admin-assisted password reset for active roster accounts; reset credentials are shown once and old sessions are invalidated.
