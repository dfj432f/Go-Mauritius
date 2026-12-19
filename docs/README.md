# Documentation home and working process

This documentation is the working specification for Go Mauritius. It describes a proposed product, not existing contracts, integrations, certifications or production capabilities. Product, engineering, operations, security, finance and legal owners must approve decisions in their areas before implementation or launch.

## Document map

- [Product requirements](product-requirements.md) — customers, local position, scope and acceptance outcomes.
- [System architecture](architecture.md) — components, data ownership, interfaces and resilience.
- [Booking, payments and Go Points](booking-payments-loyalty.md) — transactional behavior and money/reward rules.
- [Security and privacy](security-privacy.md) — threat model, authorization, privacy and response.
- [Delivery and operations](delivery-operations.md) — engineering lifecycle, validation and operating ownership.
- [Launch readiness](launch-readiness.md) — approvals and evidence required for controlled launch.
- [Backend API](backend-api.md) — local server setup, API contract and implementation boundaries.

## Requirement-to-release process

1. Give each requirement a stable ID (`GM-PROD`, `GM-BOOK`, `GM-SEC`, etc.), an owner, priority, acceptance criteria, risk and target milestone.
2. Record assumptions separately from approved decisions. An assumption must have an owner and a date by which it will be confirmed.
3. Break approved requirements into design, implementation, migration, test, monitoring and support work. Link work items to requirement IDs.
4. Review customer-facing flows with residents, visitors and partner operators. Test English and French, mobile devices, assistive technology and low-bandwidth conditions.
5. Require peer review and automated checks before merging. Changes to booking, payment, points, roles, privacy or infrastructure require a documented impact review and relevant tests.
6. Deploy through development, staging and controlled production environments. Use reversible migrations and feature flags for high-risk changes.
7. Release only when the relevant acceptance evidence is recorded. Keep a named release owner and rollback/incident contacts.
8. Review pilot metrics, customer support cases, partner feedback, incidents and reconciliation results. Update the requirements and decision log rather than silently changing policy.

## Change control

For a material product or system decision, record:

```text
Decision ID:
Date / owner:
Status: proposed | approved | rejected | superseded
Context and requirement IDs:
Options considered:
Decision and rationale:
Security / privacy / financial / operational impact:
Consequences and follow-up:
```

Update the relevant source document and acceptance criteria when decisions change. Do not copy production personal data into development or test environments. Never use an unresolved open decision as an implied approval.

## Work item template

```text
Title:
Requirement ID(s):
User / operator outcome:
Acceptance criteria (observable and testable):
Out of scope:
Dependencies / decisions:
Security and privacy considerations:
Telemetry / support impact:
Owner / milestone:
```

## Priority and release discipline

Classify work as launch-blocking, launch-required, post-pilot or later. A critical integrity, access-control, payment, privacy or security defect blocks launch regardless of feature completeness. Keep an explicit backlog of known risks; do not convert risk acceptance into a claim that the system is safe or immune.
