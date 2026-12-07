# Security Fixes

## Identity and onboarding

- Public registration is limited to a single-use active eligibility record imported by an Admin. Unknown and mismatched identities receive the same generic failure.
- NIM uses exact string matching; name whitespace/case and program aliases are normalized before comparison. Angkatan must match exactly.
- Regular accounts are Admin-created. Re-import validates identity and preserves existing linked credentials. A matching pre-existing unlinked account is linked without credential changes; mismatches stop the batch.
- Credentials are hashed. Initial/reset passwords are returned through Admin-only no-store responses and audited. Account recovery invalidates old sessions through `token_version`.
- The roster migration is additive and backfills existing entries as regular/Admin-imported without deleting roster or academic data.

## Existing audited controls

- Login and registration attempts are throttled by IP and IP-plus-identity with a cooldown and `Retry-After` response.
- Production disables OpenAPI docs; CORS, CSP, security headers and HTTPS HSTS are environment-aware.
- Login resolves one exact account before verifying its password; role comes from the stored account.
- Academic rules are validated server-side; timestamps serialize in UTC and render in Asia/Jakarta.
- Gemini authentication uses a request header rather than a URL query parameter.

## Limits

The rate limiter is process-local and does not coordinate multiple app workers or survive restarts. No self-service email/SMS recovery is configured. Public UHAMKA pages reviewed for this task do not document a CourseRecom-authorized identity API, so roster import remains the trusted source. PostgreSQL and hosted proxy behavior require deployment-environment verification.
