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

Public registration is disabled (HTTP 410). Admin Prodi imports the official student roster. Production login, existing sessions and password recovery require an active roster entry linked to the same NIM and user ID, with source `admin_import` and a verification timestamp.

Migration-only links do not establish official enrollment. An authorized administrator must import the verified roster to reconcile legacy accounts. Matching accounts retain their credentials.

The rector decree reference `959_A.07.05_2018` was not treated as a technical NIM specification or API authorization. An administrator should validate the policy text and applicability with the university before changing eligibility rules.
