# Security and privacy requirements

**Status:** Proposed baseline; independent review and legal confirmation are required.

**Prototype status:** The local server demonstrates password hashing, expiring email-verification tokens, `HttpOnly` session cookies, CSRF/origin checks, login throttling and per-customer booking authorization. These controls have not been independently reviewed; Python's development HTTP server and local SQLite are not a production security boundary.

## 1. Security objective and threat model

No website can be guaranteed immune to attacks or outages. The objective is to prevent foreseeable failures, limit damage, detect incidents quickly and recover reliably. Use OWASP ASVS as a verification baseline and adapt its version/level with the security owner before implementation.

Design against account takeover, credential stuffing, cross-customer and cross-partner access, booking/price manipulation, inventory abuse, payment fraud, malicious uploads, insider misuse, supplier/API compromise, dependency/supply-chain compromise, data leakage and denial of service.

## 2. Identity and access

- Use a managed identity service with modern password hashing, breached-password controls, rate limiting, secure recovery and optional passkeys/MFA. Do not store plaintext passwords or recovery tokens.
- Require verified email before checkout; use short-lived, single-use confirmation and reset tokens. Rate-limit sign-in, recovery and verification.
- Use secure, HttpOnly, SameSite cookies; CSRF protections; session rotation/revocation; short staff sessions; step-up verification for sensitive account changes.
- Require MFA for partner/admin/support/finance accounts. Protect admin access separately and require least privilege.
- Check authorization server-side on every object and operation; never rely on hidden buttons or caller-supplied IDs.
- Scope partner queries to organisation membership, customer data to authenticated subject, and support views to an assigned case with masked fields by default.
- Finance refunds/payouts use policy limits, a second approval for exceptional/high-value actions and tamper-resistant audit history.
- Notify customers about account email/security changes. Provide active sessions and sign-out-everywhere.

Required tests: cross-account and cross-partner access attempts with copied URLs/API IDs, revoked session use, expired/reused recovery token, duplicate identity, privilege escalation and account change notification.

## 3. Application and platform controls

- Validate all input against schemas; use parameterized database operations and context-appropriate output encoding.
- Apply CSP, security headers, secure file upload limits/type validation/scanning and safe content handling.
- Enforce TLS, private database access, encryption at rest, restrictive network policies and separate service identities.
- Use WAF, rate limits and bot controls; cap request/body sizes and expensive search behavior.
- Keep secrets in a managed vault; rotate credentials and audit retrieval. Never commit secrets.
- Pin/review dependencies, run dependency and secret scans, SAST/DAST, peer review and signed/protected releases.
- Define vulnerability patch SLAs and a security contact/escalation path; arrange independent penetration testing before launch and after material changes.
- Centralize tamper-resistant audit logs. Redact personal/financial data and never log passwords, tokens, full card data or CVV.
- Test encrypted backups and off-account recovery. Restrict break-glass access, log it and review afterward.

## 4. Privacy by design

Maintain a data inventory, purpose/legal basis, data subject, access, vendor/transfer, retention period and disposal method for each category. Collect only details required to deliver a booking. Phone is optional unless operationally necessary; residency must not be inferred from email/SMS verification. Avoid identity-document collection unless a justified and approved partner process requires it.

Implement consent records for optional marketing, profile export/access/correction/deletion request workflows, retention and anonymization rules, and vendor processing agreements. Keep required financial/booking retention separate from optional account/profile data. Do not copy production personal data into development/test environments.

Confirm Mauritius Data Protection Act 2017 duties, registration, overseas hosting safeguards, breach notification workflow and GDPR applicability with qualified counsel/privacy lead. Confirm the applicable notification deadline and regulator/customer process before production; this document is not legal advice.

## 5. Incident response

Assign a primary and backup incident lead, privacy lead, engineering lead, support lead and legal contact before production. Run a tabletop exercise covering account compromise, exposed data, malicious payment callback, supplier outage and ransomware/backup restoration.

1. Triage severity and contain affected credentials, service, network or integration.
2. Preserve evidence and tamper-resistant logs; record a timeline and decision owner.
3. Assess data, customer, payment and booking impact; notify privacy/legal leadership immediately.
4. Restore from trusted sources, rotate exposed secrets, verify financial state and monitor for recurrence.
5. Communicate with affected customers/regulators as required by law and counsel.
6. Complete post-incident review, corrective actions, owners and deadlines without blame.

## 6. Launch security evidence

Keep a current threat model, access matrix, data inventory, vendor review, ASVS control evidence, scan results, penetration test remediation, incident contacts, backup/restore result, account and tenant-isolation tests, payment webhook tests and signed risk exceptions. Critical/high security findings block public launch; accepted exceptions need named risk owner, expiry and compensating controls.

## 7. References

- OWASP Application Security Verification Standard: https://asvs.owasp.org/
- Mauritius Data Protection Office / Data Protection Act 2017: https://dataprotection.govmu.org/
- PCI SSC hosted payment page guidance: https://www.pcisecuritystandards.org/faqs/1438/ (confirm current scope with the acquirer)
