# CourseRecom — Improvement and QA Report

**Audit date:** 7 December 2026

**Branch:** `fix/dual-onboarding-security-and-qa`

**Scope:** backend, frontend, account security, recommendation rules, KHS/KRS workflows, documentation, and local validation.

## 1. Summary

The audit corrected recommendation eligibility and semester-specific mandatory-course classification; restricted student identity to official roster accounts in production; removed public student self-registration; added Admin-only roster account creation with a shared initial password and optional password-change suggestion modal; added password recovery using the current or Admin-issued temporary password; tightened identity lookup, production API exposure, CORS, and HTTP response headers; made course-interest options configurable by Admin; added server-side KRS draft persistence; and standardized UTC timestamps/WIB display.

The originally failing four backend scenarios were fixed by correcting eligibility behavior and aligning test catalog fixtures with the supported elective categories. Their assertions were retained. A Playwright browser smoke test was updated for roster-provisioned accounts and the new login flow. A new secure, audited admin password-reset action was added during this follow-up.

## 2. Findings and root causes

| Finding | Root cause | Change |
| --- | --- | --- |
| BUG-08 recommendations omitted required semester courses | Generic `wajib lulus` prerequisite notes were confused with mandatory-course labels, and semester-specific notes were not consistently scoped. Optional course types and selected specialization matching also needed consistent handling. | Mandatory labels now require an explicit `Wajib` classification or `Wajib Semester N` that matches the target semester. Elective eligibility considers enrichment and the selected `Peminatan ...` category. Mandatory and optional lists remain separate; selection is revalidated server-side. |
| BUG-02 unverified student registration | The earlier hard block also prevented eligible lanjut studi students from registering, while old imports could replace a pre-existing account's password. | Admin roster import is the only student-account creation path for regular and continuing-study students alike. Public signup is disabled (HTTP 410). New student accounts use the shared initial password `uhamka123`; the login screen suggests changing it with a dismissible modal, but does not force the change. A matching pre-existing account is linked without changing its password; identity conflicts stop the atomic import. Lupa Password accepts the current or Admin-issued temporary password before saving a new password. |
| BUG-01 unlimited failed login attempts | Login had no attempt throttling. | Added lock-protected IP and IP-plus-identity windows, cooldown, `Retry-After`, configuration, and generic credential errors. |
| BUG-03 public API docs in production | FastAPI docs routes were always enabled. | `/docs`, `/redoc`, and `/openapi.json` are disabled for `prod`/`production`, while available in development/testing. |
| BUG-04 missing security headers | No HTTP middleware set browser security headers. | Added CSP, `X-Frame-Options`, `X-Content-Type-Options`, Referrer/Permissions policies, and HTTPS-only production HSTS. |
| BUG-05 D grade configuration mismatch | Default runtime treated D as passing while example environment files omitted D. | `.env.example`, cloud example, README, and runtime defaults now consistently include D as passing. |
| BUG-06 ambiguous login lookup | Login performed lookup and password authentication separately, with wildcard matching. | One exact NIM or case-insensitive username/email query now resolves one account; ambiguous identities fail closed and password is checked against the token recipient. |
| BUG-07 login usability and recovery | Login asked users to select a role, used a vague identity label, lacked password visibility, and had no working recovery path. | Login uses “NIM atau Username”, infers role from the authenticated account, and has a show/hide control. Password recovery is admin-assisted: the Admin verifies identity, resets an active roster-linked account, and gives a one-time temporary password privately. |
| BUG-10 UTC/WIB display | Naive database timestamps were serialized without timezone offsets, so browsers parsed UTC as local time. | Naive stored UTC values serialize with `+00:00`; browser dates explicitly use `Asia/Jakarta`. |
| BUG-11 footer and specialization mismatch | Footer text and STI interest labels differed between UI, backend, and documentation. | Footer says Kelompok 2. STI choices are Manajemen Sistem Informasi and Kecerdasan Bisnis, with the former label retained as a legacy alias. |
| CORS allowed broad development origins in production | Local preview origins and regex were enabled regardless of environment. | Local origins/regex only apply outside production; production uses `FRONTEND_URL` plus validated `CORS_ALLOWED_ORIGINS`. |
| Gemini key in URL | The unused explainer sent `key` as a query parameter. | The explainer now uses `x-goog-api-key`, bounded timeouts, and configurable model name. Repository search confirms this module is currently not called by application routes. |
| Numeric KHS code could be lost | Pipe-delimited numeric codes could be interpreted as row numbers. | Parser tests preserve six-or-more-digit numeric course codes and validate pipe-separated fields. |
| KRS draft only in browser storage | Draft state was saved only in local storage. | Added an authenticated server draft endpoint and frontend autosave/restore. Drafts do not reserve seats; final submission validates classes and capacity. |

## 3. Files changed

- **Backend security/config:** `backend/app/config.py`, `backend/app/deps.py`, `backend/app/main.py`, `backend/app/services/login_rate_limit.py`, `backend/app/api/routes/auth.py`, `backend/app/api/routes/admin.py`.
- **Academic workflows/data:** `backend/app/services/recommendation.py`, `backend/app/services/academic.py`, `backend/app/services/program_interests.py`, `backend/app/services/time_utils.py`, `backend/app/api/routes/mahasiswa.py`, `backend/app/api/routes/dosen.py`, `backend/app/ai_explainer.py`.
- **Backend regression tests:** `backend/tests/test_api_rbac.py`, `test_khs_parser.py`, `test_khs_workflow.py`, `test_kprs_workflow.py`, `test_profile_regressions.py`, `test_recommendation_scoring.py`, `test_security_completion.py`, `test_student_roster.py`, `test_validation.py`, `test_ai_explainer.py`.
- **Frontend:** `frontend/src/App.jsx`, `frontend/src/index.css`, `frontend/src/data/guideSections.js`, `frontend/src/data/programInterests.js`, and `frontend/src/utils/formatDateTime.js` plus its unit test. `frontend/package.json` adds the Node test command.
- **E2E/config/docs:** `e2e/run_browser_smoke.py`, `e2e/requirements.txt`, `.env.example`, `env.cloud.example`, `README.md`, `CHANGELOG.md`.
- **Audit report:** `IMPROVEMENT_REPORT.md`.

## 4. Database and deployment changes

Migration `20261207_07` adds roster onboarding metadata. Migration `20261207_08` backfills roster links for structurally complete, active legacy student accounts while preserving their password hashes and token versions; incomplete or conflicting records remain for Admin review. Student self-registration is disabled. Configurable program-interest choices continue to use the existing `system_settings` table. The configured environment files include D as passing and document limiter settings and CORS origins.

The reset credential endpoint is Admin-only, rejects accounts not linked to an active official roster, generates a random temporary password, invalidates previous sessions by incrementing `token_version`, writes an audit event, and sends `Cache-Control: no-store`. Identity verification happens outside the application before the Admin invokes reset; the application does not claim to verify an email address it has not validated.

## 5. Tests and build results

### Before changes

- Backend: **119 passed, 4 failed** out of 123.
- The four failures were the advisor review, mandatory/optional separation, KHS recommendation filtering, and KPRS capacity/release scenarios named in the prompt.

- Backend final dual-onboarding run: **135 passed** (including the new registration and roster tests).
- Frontend Node unit tests: **3 passed**.
- Frontend lint: passed with **4 React hook warnings** (3 `set-state-in-effect`, 1 `preserve-manual-memoization`).
- Frontend production build: passed.
- Playwright Chromium browser E2E: passed, including Admin roster import, regular re-import, the optional password suggestion modal, Admin password reset, and password recovery using the Admin-issued temporary password.
- Admin password-reset backend test verifies old password and token fail, temporary password works, response caching is disabled, and an audit record is written.
- `git diff --check`: passed before staging.

The tests do not bypass assertions, skip failing cases, or weaken academic validation. Onboarding regression tests cover Admin account creation using the shared initial password, disabled public signup, safe linking of identity-matched legacy accounts, and password recovery using the one-time password generated by Admin.

## 6. End-to-end coverage

The Playwright flow verifies Admin login/session cookie security, roster template download, regular import and credential export, re-import without credential rotation, eligibility-only import, self-registration and student login, Admin password reset, KHS upload entry, password visibility, and the footer label. Backend integration tests cover KHS preview/confirmation, recommendation filtering, draft persistence, KRS/KPRS capacity behavior, advisor review, roster security, and reset invalidation.

The browser suite does not yet automate the entire multi-role journey from real PDF upload through course selection, advisor review, and official KRS preview in one Playwright scenario. Production PostgreSQL and hosted-domain/proxy behavior are also not exercised locally.

## 7. Remaining risks and follow-up work

- Login attempt counters are concurrency-safe within one Python process but held in memory. They reset on process restart and are not shared across multiple workers. Deployments with multiple workers should use Redis or a shared database limiter.
- Password recovery is Admin-assisted after out-of-band identity verification; there is no email/SMS self-service reset because the repository has no verified recovery channel or mail delivery configuration.
- Frontend unit tests are focused on specialization normalization and timezone formatting. Calculation, schedule-conflict, SKS, prerequisite, and larger component tests remain to be added.
- The Playwright test is a browser smoke flow, not a complete scenario for every student/advisor/admin function.
- `App.jsx`, `admin.py`, and `mahasiswa.py` remain large modules. Broad modularization was not included because it would create a large unrelated regression surface for this focused audit.
- PostgreSQL deployment, proxy trust configuration, and production CORS values still need validation in the hosted environment.
- Existing Alembic `datetime.utcnow()` deprecation messages and SQLAlchemy cleanup warnings remain.

## 8. Conclusion

The scoped behavior changes have backend, frontend, and browser-level test coverage. The admin-assisted password reset provides a recovery operation without accepting an unverified self-service identity claim. The full browser workflow and production-host integration remain follow-up work rather than being reported as complete.
