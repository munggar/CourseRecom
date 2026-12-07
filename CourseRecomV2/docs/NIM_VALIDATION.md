# NIM Validation and Trusted Source

NIM is handled as an identifier string, preserving leading zeroes and using exact lookup. No guessed length or digit pattern is treated as proof of UHAMKA identity.

## Public references reviewed

- [CONNECT UHAMKA login](https://connect.uhamka.ac.id/login) describes login identifiers (including student NIM) and WhatsApp OTP for the phone number already registered with the campus.
- [PMB UHAMKA registration](https://pmb.uhamka.ac.id/app/register) exposes admissions categories including Reguler and RPL.
- [PMB registration instructions](https://pmb.uhamka.ac.id/tatacara-pendaftaran/) describe admissions registration steps.
- [FKIP policies](https://fkip.uhamka.ac.id/kebijakan/) is a public policy reference.
- [BPTI UHAMKA](https://bpti.uhamka.ac.id/id) describes campus digital services.

These public pages do not document an authorized identity-verification API for CourseRecom. The application does not scrape login forms, guess internal endpoints, connect directly to a campus database, or ask for SSO credentials. The cited public information also does not by itself authorize a CourseRecom integration or prove a user's identity.

## Current validation source

The Admin-imported `student_roster_entries` table is the trusted CourseRecom source. For self-registration the backend requires exact NIM equality and matches normalized full name, canonical program name and exact angkatan, then checks that the record is active, in self-registration mode, eligible, in an eligible academic status, and not already linked. Registration is throttled and an eligibility row is consumed only when the account and roster link commit successfully.

The source workbook must come from an authorized campus/prodi process. A record awaiting Admin confirmation is not currently accepted as eligible. If an unlinked account matches the imported identity, Admin import links it while preserving its password; a mismatch is rejected for manual review.

The rector decree reference `959_A.07.05_2018` was not treated as a technical NIM specification or API authorization. An administrator should validate the policy text and applicability with the university before changing eligibility rules.
