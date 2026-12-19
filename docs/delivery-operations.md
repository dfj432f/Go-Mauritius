# Delivery and operations

## 1. Proposed delivery stages

| Stage | Indicative duration | Deliverables and exit evidence |
| --- | --- | --- |
| Discovery | 2–3 weeks | Resident/tourist research, competitor and like-for-like offer review, 15–30 partner interviews/commitments, legal classification, MVP and acceptance criteria. |
| Design | 2–3 weeks | Original identity/design system, responsive prototype, user testing, service blueprints, data schema, threat model and architecture decisions. |
| Build | 8–12 weeks | Accounts, catalogue, booking, partner portal, hosted checkout, rewards, restricted operations/support and automated tests. |
| Verification | 3–4 weeks | Sandbox/live controlled payment checks, security review, concurrency/load/accessibility tests, restore and incident rehearsal. |
| Pilot | 2–4 weeks | Limited verified partners/customers, monitored fulfilment, daily reconciliation, support feedback and defect remediation. |
| Scale | Ongoing | Expand supply, improve integrations, tune capacity, add categories/languages based on evidence. |

Durations are planning estimates, not commitments. Regulatory, partner, provider and security dependencies can change the schedule.

## 2. Engineering workflow

- Keep a prioritized backlog linked to requirement IDs, accountable owner, acceptance tests and milestone.
- Work in small changes with peer review, automated CI, dependency/secret scanning, tests and documented migrations.
- Require staging approval, smoke tests and rollback plan for production. Use feature flags and reversible schema changes for high-risk booking/payment work.
- Protect main/release branches and production secrets; do not use real customer data outside production.
- Publish release notes, support impact and on-call handover for each release.
- Record a post-release review for incidents, payment/reconciliation anomalies or customer-impacting regressions.

## 3. Verification strategy

### Automated and functional

Unit, API integration, database transaction, end-to-end, migration, accessibility, localization, browser/device and contract tests. Cover registration/recovery, multi-device persistence, listing/search, quote snapshots, booking transitions, cancellations/refunds, points, partner scope and operations audit.

### Security and integrity

Cross-account/cross-partner access, CSRF/session revocation, expired recovery, webhook signature/replay/duplicate/delay, forged payment redirect, amount/currency mismatch, simultaneous final-unit checkout, idempotency, hold expiry, double voucher redemption, loyalty reversal and staff approval workflow.

### Resilience and performance

1,000 active sessions, 200 requests/second sustained and 600 requests/second burst with representative data and read/write profile; load/soak, dependency timeout, queue backlog/backpressure, gateway/supplier outage, failover and restore. Verify safe degraded browsing and that unsafe purchases pause.

### Launch gates

No unresolved critical/high security findings; no oversell, duplicate charge or duplicate points in integrity suite; successful payment reconciliation; verified support/finance runbooks; performance targets measured at agreed load; accessible EN/FR key flows; proven backup restore; licensed/contracted partners; approved legal, privacy and merchant/gateway arrangements.

## 4. Operating roles

Assign named primary and backup owners before production.

| Role | Accountability |
| --- | --- |
| Product owner | Scope, experience, acceptance and priority. |
| Engineering lead | Architecture, delivery, reliability and release/incident coordination. |
| Security/privacy owner | Threat model, controls, privacy governance, incident escalation and review. |
| Partner manager | Due diligence, licensing evidence, offer accuracy, inventory quality and escalation contacts. |
| Finance owner | Daily reconciliation, refund/payout approvals, financial controls and statements. |
| Support owner | Customer cases, booking/weather disruption, response expectations and escalation. |

## 5. Operating cadence

- Daily: booking exceptions, ambiguous payments, fraud alerts, gateway reconciliation and urgent partner/customer cases.
- Weekly: conversion, partner response, refund backlog, inventory accuracy, incidents and release quality.
- Monthly: restore test, staff/access review, cost/capacity review, loyalty liability and risk-register review.
- Quarterly or after material change: threat-model refresh, vendor/permissions review, failover and incident tabletop.

Maintain an on-call rotation, escalation contacts, customer communications templates and status page process. Set hours, response-time targets and emergency coverage before public launch; do not imply 24/7 human support unless staffed.

## 6. Observability

Use request IDs and audit-safe business events such as `booking.confirmed` and `payment.refunded`. Track user-visible success/error rates, p95/p99 latency, inventory hold expiry, queue age, webhook lag, reconciliation breaks, refund duration and provider availability. Alert on actionable thresholds with an owner and runbook. Redact tokens, contact details and payment data; keep audit logs tamper-resistant and access-limited.

## 7. Business continuity

Document recovery order, RTO/RPO owners, cloud/provider contact, restore procedures, key rotation, external dependencies and manual reconciliation. Test restore from an isolated backup and reconcile every potentially lost financial event. Degraded mode must prioritize safe browsing and clear communication over accepting bookings that cannot be confirmed.
