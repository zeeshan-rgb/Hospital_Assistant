# Security and privacy

A design reference is India's DPDP framework. **No compliance is claimed.**

## Implemented

- Argon2 password hashing; HttpOnly, SameSite=Lax session cookie; logout and deactivation revoke sessions.
- State-changing requests need a custom header (cross-site request forgery defence); no CORS is enabled.
- Role checks on the server; a doctor needs an appointment to see a patient, plus consent to see reports.
- PDF type, size, page and password checks; generated file names; authorised, no-store downloads.
- Rate limits on registration, login, upload and assistant; audit log without clinical content.
- Consent grant and withdrawal, data export, account deletion.

## Known gaps before any real use

- No password reset, email verification or multi-factor authentication.
- Uploaded files and database are not encrypted at rest by the application; TLS must be added in front.
- No malware scanning of uploads; PDFs are parsed in the API process.
- No automatic retention policy. Account deletion removes all linked rows; real hospitals must retain some.
- Audit log is an ordinary table, not tamper-evident.
- Groq receives assistant questions and passages; no data processing agreement is in place.
- Emergency and restricted-request rules are keyword patterns, not clinician-reviewed; phrasing can slip past.
