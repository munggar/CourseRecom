# CourseRecom quality audit — 2026-12-07

## Findings addressed

- **Recommendation rules:** generic `wajib lulus` prerequisite text no longer makes a course mandatory. `Wajib Semester N` applies to that semester only; mandatory courses stay separate from optional recommendations. Enrichment courses and selected specialization courses remain eligible through their type/category.
- **Student identity:** regular students receive Admin-created accounts; eligible lanjut studi students can self-register once against an Admin-imported eligibility row. Production login and sessions require an active roster row linked to that exact account. Matching existing accounts link without password changes; identity mismatches require Admin review.
- **Authentication and deployment:** login identities use exact case-insensitive username/email matching (and exact NIM matching), ambiguous matches fail closed, login attempts are throttled, production docs are disabled, CORS is explicit, and responses include security headers.
- **Academic settings and data:** D is included in the default passing-grade policy; STI specialization choices use Manajemen Sistem Informasi and Kecerdasan Bisnis; Admins can edit interest choices by program; KHS text parsing preserves numeric course codes and leading zeroes.
- **Drafts and times:** KRS drafts persist through an API without reserving class seats; final submission still revalidates selections and capacity. API timestamps now include a UTC offset, and the frontend displays WIB.
- **Credential handling:** the Gemini key is sent in `x-goog-api-key`, not in a URL query parameter. This explainer module is not currently connected to recommendation routes.
- **UI and guidance:** removed role selection and public signup from login, added password visibility toggle, updated the footer and account-recovery guidance, and corrected stale README/user-guide instructions.

## Validation run

- Backend: `python -m pytest -q --basetemp=.qa_run_tmp` — **132 passed**.
- Frontend: `npm run test` — **3 passed**; `npm run lint` — passed with 4 pre-existing React hook warnings; `npm run build` — passed.
- Browser smoke: `python e2e/run_browser_smoke.py` — passed using Chromium and the local test backend.
- `git diff --check` — passed.

## Remaining scope and limits

- The login throttle is concurrency-safe within one Python process, but uses memory; multiple workers do not share counters, and process restarts clear them. Use a shared Redis/database limiter before deploying multiple backend workers.
- Frontend unit coverage is focused on specialty normalization and timezone formatting. It does not yet cover the larger dashboard and recommendation components.
- The browser E2E covers login/session behavior, admin roster provisioning, and key UI copy. It does not exercise every student, advisor, KHS, KRS, and KPRS path in a real multi-role browser session.
- The large `App.jsx` remains monolithic; broad UI modularization was not part of the verified changes.
- Production PostgreSQL, external proxy headers, and real hosted-domain CORS settings were not exercised in this local test run. Existing Alembic deprecation warnings and SQLAlchemy cleanup warnings remain outside this change.
