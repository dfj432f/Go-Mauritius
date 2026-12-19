# Launch readiness and open decisions

This is the evidence checklist for a controlled launch. A checkbox is not complete until an owner links evidence. The list is deliberately a gate, not a claim that the current prototype is production-ready.

## 1. Decisions to approve

- [ ] Confirm product name, domain, trademark and brand/media rights.
- [ ] Approve target audiences, categories, pilot regions, support hours and customer promise.
- [ ] Confirm commercial model, partner commission, cancellation/deposit terms and settlement cadence.
- [ ] Obtain Tourism Authority guidance on online travel agency classification and all required licences/approvals.
- [ ] Obtain legal/accounting/bank approval for merchant-of-record or agency model, invoicing, VAT, settlement and payment-service obligations.
- [ ] Select gateway/acquirer and verify merchant eligibility, hosted checkout, 3-D Secure, webhook signing, sandbox, refunds, settlement and support contractually.
- [ ] Select identity, cloud, email/SMS, maps/search and support vendors after security, privacy, data-transfer, latency, cost and exit-plan review.
- [ ] Approve data inventory, retention, privacy notice, terms, cancellation/refund terms, cookies, marketing consent and data-subject request process with counsel.
- [ ] Approve Go Points funding, accounting, consumer rules, expiry and refund policy before enabling rewards.
- [ ] Approve capacity model, service targets, refund approval threshold, staffing and security-review budget.

## 2. Partner/supply readiness

- [ ] Pilot partners are contracted and identity/licensing/authorisation evidence is recorded.
- [ ] Each offer has verified description, inclusion/exclusion, capacity, prices, taxes, blackout dates, cancellation policy and escalation contact.
- [ ] Inventory source/freshness and instant-confirmation vs request-to-book behavior are tested.
- [ ] Partner access is tenant-scoped; staff roles and leavers process are tested.
- [ ] Voucher check-in and duplicate-redemption rejection are tested with partner operators.

## 3. Customer/account readiness

- [ ] Browsing works without an account; checkout requires verified identity.
- [ ] Email verification and recovery tokens expire and are single-use; session revocation works.
- [ ] Account and booking persistence works after logout and on another device.
- [ ] Search criteria persist through sign-in; EN/FR content and errors are reviewed.
- [ ] Accessibility target is evaluated against WCAG 2.2 AA for core journeys and mobile.
- [ ] Prices are final/transparent; resident eligibility is explicit and no email/SMS proof is treated as residence evidence.

## 4. Booking, payment and finance readiness

- [ ] Quote/terms snapshots, hold expiry and concurrent final-unit tests pass.
- [ ] Repeated checkout/payment requests are idempotent.
- [ ] Decline, timeout, delayed, duplicate, forged, replayed and amount/currency-mismatched webhooks are tested.
- [ ] Payment confirmation only follows server-side verification; late payment and unavailable stock reconciliation is proven.
- [ ] Refund, partial refund, chargeback/dispute and pending states are visible and reconciled.
- [ ] Daily gateway-to-booking-to-bank reconciliation and partner statements are rehearsed.
- [ ] Support and finance can resolve ambiguous payment without direct database edits.
- [ ] PCI DSS scope is confirmed with the acquirer; no card data is stored or logged by the application.

## 5. Security, privacy and resilience readiness

- [ ] Threat model, data inventory, vendor agreements and access matrix are approved.
- [ ] Cross-customer and cross-partner authorization tests pass, including copied IDs/URLs.
- [ ] Staff MFA, least privilege, step-up approval, audit logs and access revocation are verified.
- [ ] Critical/high security findings are resolved; independent penetration test remediation is evidenced.
- [ ] Dependency, secret, SAST/DAST scans and signed/protected release controls are operational.
- [ ] Security/privacy incident owners, legal contacts, customer communications and escalation tree are tested.
- [ ] Load/soak, failover, gateway/supplier outage, queue backpressure and rate-limit tests meet approved targets.
- [ ] Encrypted off-account backup restoration meets approved RTO/RPO; potentially lost financial events are reconciled.
- [ ] External monitoring, alerts, status page and support runbooks are operational.

## 6. Pilot go/no-go record

```text
Release / date:
Decision: GO | NO-GO | CONDITIONAL PILOT
Release owner:
Product sign-off:
Engineering/reliability sign-off:
Security/privacy sign-off:
Finance/payment sign-off:
Partner operations sign-off:
Open risks and named owners:
Evidence links:
Rollback trigger and owner:
Next review date:
```

Any conditional exception must have a named risk owner, compensating controls, expiry and explicit scope. A public launch must not proceed while a critical integrity, payment, privacy, security, licensing or recovery gate is unresolved.

## 7. Reference links

- MariDeal overview: https://marideal.freshdesk.com/support/solutions/articles/153000141357-welcome-to-marideal
- MCB e-commerce solutions: https://mcb.mu/sme/pay/electronic-payments/e-commerce-solutions
- PCI SSC hosted payment page FAQ: https://www.pcisecuritystandards.org/faqs/1438/
- OWASP ASVS: https://asvs.owasp.org/
- Mauritius Data Protection Office: https://dataprotection.govmu.org/
- Tourism Authority online travel agency licence checklist: https://www.tourismauthority.mu/wp-content/uploads/2025/05/ONLINE-TRAVEL-AGENCY.pdf
