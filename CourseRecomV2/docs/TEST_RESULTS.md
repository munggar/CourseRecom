# CourseRecom Test Results

Date: 7 December 2026. Branch under verification: `fix/dual-onboarding-security-and-qa`.

## Latest local run

Final local results for the current implementation:

- Backend `pytest`: **135 passed** (72.41 s). Includes fresh/legacy migration tests and the new grade/course/reset limiter regressions. Retest used a project-local `--basetemp` after Windows denied access to pytest's shared temporary directory.
- Frontend unit tests: **3 passed**.
- Frontend production build: **passed**.
- Frontend lint: **passed with four existing React warnings** (3 `set-state-in-effect`, 1 `preserve-manual-memoization`).
- Playwright Chromium E2E: **passed** for Admin regular import, re-import without credential rotation, eligibility-only import, lanjut studi registration/login, password reset, and student dashboard/KHS entry.
- Submission ZIP builder: **passed**, 130 files packaged; validation found no `.vscode`, database, actual environment secrets, or `DATA MK UNTUK-ADMIN COURSE RECOM.xlsx` entries.
- Python compile check: **passed**.
- Push: branch commit was confirmed on `origin/fix/dual-onboarding-security-and-qa`.
- GitHub Actions: no run exists for this feature branch. The workflow runs on PRs targeting `main` and pushes to `main`; no PR was opened because `gh auth status` returned HTTP 401 for the configured account.

The onboarding regression tests cover:

- Regular Admin import, one-time credentials and safe re-import.
- Eligibility-only import with no account creation.
- Successful no-invitation self-registration and login.
- Duplicate registration, unknown NIM and mismatched name rejection.
- Identity-matched legacy account linking without password rotation; mismatches stop the import.

The existing Python suite also covers the recommendation, KHS, KRS/KPRS, account security, timestamp and authorization regressions documented in the improvement report.

## Coverage boundary

The browser E2E covers both onboarding routes and related account handling. Academic backend integration tests cover KHS confirmation, recommendations, server-side draft, advisor review, KRS and KPRS. The Playwright flow does not yet automate the entire KHS-to-official-KRS-to-KPRS journey in one browser scenario. Hosted PostgreSQL, production proxy, external SSO, and a campus identity API are not exercised.

No test result is described as passing unless it is recorded from the final local run. GitHub Actions status is reported separately after push if GitHub authentication permits it.
