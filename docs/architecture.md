# Proposed system architecture

**Status:** Proposed; vendor and hosting choices require evaluation and approval.

## Current local implementation

The repository includes a standard-library Python HTTP server, SQLite development database, JSON sample catalogue and same-origin browser API. It supports account registration, email verification, independent persistent sessions, logout, catalogue search, authenticated customer booking/points reads, transactional sample-inventory holds, expiry/cancellation and request idempotency. This deliberately differs from the proposed production stack below. It is an executable prototype for local development, not a production architecture or an invitation to accept real payments.

## 1. Architectural approach

Start with a modular application, not independently operated microservices: customer, partner and restricted operations interfaces share versioned APIs and well-defined business modules. Keep booking, payment state, inventory and the points ledger strongly consistent in a managed relational database. Split components only when operational evidence justifies the added failure modes.

## 2. Logical topology

```text
Customers / partners / staff
          |
DNS, CDN, TLS, WAF, bot and DDoS controls
          |
Load balancer / stateless web and API application
     |               |                  |
Managed identity  PostgreSQL        Durable queue
                     |                  |
                 Redis cache       Background workers
                                        |       |
                                Payment provider  Email/SMS
                                        |
                              Validated webhook endpoint
```

Use private network access for the database and queue; separate service identities and secrets for each environment. Use the CDN for approved public assets, not authenticated personal or booking data.

## 3. Suggested technology direction

- Web: Next.js/TypeScript or equivalent, server-rendered public content, accessible responsive UI.
- API: typed Node.js/NestJS or equivalent, versioned REST, schema validation and explicit authorization.
- Data: managed PostgreSQL with multi-zone availability, encryption and automated backups.
- Queue/cache: managed durable queue for retries, notifications, reconciliation and expiry; Redis only for disposable cache/coordination where correct.
- Media: private object storage with scanning and signed access; approved public derivatives via CDN.
- Identity: managed identity provider with MFA/passkeys options, verified email and secure recovery.
- Operations: infrastructure as code, managed secrets, centralized metrics/logs/traces, alerting and tested deployment rollback.

Select vendors only after Mauritius latency testing, data-transfer/privacy review, regional availability, support/SLA, price, backup/export and contractual assessment. Do not treat any recommendation as a selected vendor or signed integration.

## 4. Business modules and ownership

| Module | Owns | Invariants |
| --- | --- | --- |
| Identity/access | Provider subject, account status, role memberships, sessions | No password or recovery token stored in application profile; authorize every object access. |
| Catalogue | Listing content, partner, media approval, publish status | Only verified/approved listings publish; partner tenant scope is enforced. |
| Inventory | Offer, date/slot, contracted capacity, freshness/version | Final availability is transactional; cache cannot authorize a booking. |
| Booking | Quote snapshot, hold, reservation state, voucher | Unique idempotency key and explicit state transitions; immutable quote/policy snapshot. |
| Payment/settlement | Attempts, provider events, refund and settlement ledger | Provider event unique/replay-protected; amount/currency/order match; no card credentials stored. |
| Rewards | Append-only points entries and reservations | Unique source event; no negative spendable balance; compensating entries, not history edits. |
| Support/audit | Cases, restricted evidence, staff action log | Minimum case access, masked by default, actor and outcome recorded. |

## 5. Data and API conventions

Core records: User, Organisation, Membership, Listing, Offer, Inventory, Quote, Booking, PaymentAttempt, ProviderEvent, Refund, PointsEntry, Review, SupportCase, Settlement and AuditEvent. Include tenant/customer ownership in relational constraints or query scopes. Use integer minor currency units, explicit ISO currency, UTC instants plus the configured Mauritius time zone for presentation/business calendars.

Proposed API surface:

```text
GET  /v1/listings
GET  /v1/listings/{id}/availability
POST /v1/quotes
POST /v1/bookings
POST /v1/bookings/{id}/payment
POST /v1/webhooks/payments
GET  /v1/me/bookings
GET  /v1/me/points
POST /v1/bookings/{id}/cancel
GET/POST /v1/partner/inventory
GET  /v1/partner/bookings
```

Document request/response schemas, auth scope, idempotency, pagination, stable error codes and request IDs in OpenAPI. Use 409 for conflicting/unavailable inventory, 429 for throttling, and 503 for temporary service unavailability. Never return stack traces or secrets. Treat webhooks as untrusted until signature, replay window, provider transaction and local booking state are verified.

## 6. Reliability and scaling

- Scale stateless app instances horizontally; use connection pooling and indexed query plans.
- Cache only safe-to-cache public content. Availability shown to browse can be stale-labeled; checkout must transact against authoritative inventory.
- Use bounded queues, timeouts, circuit breakers, backpressure and exponential retry with jitter. Avoid retrying non-idempotent external operations blindly.
- Notifications do not block booking confirmation. Durable events allow retries and reconciliation.
- On supplier, payment or database degradation, keep safe browsing available but pause unsafe sales. Display clear status and support routes.
- Monitor external availability, API latency/error rate, database saturation, queue age, webhook lag, hold expiry and reconciliation exceptions.
- Test backups, restoration, failover and financial-event recovery. Store an encrypted backup copy in a separate account/security boundary.

## 7. Environments and delivery

Use isolated development, staging and production accounts/projects, separate secrets and least-privilege roles. Use synthetic data outside production. Apply reviewed schema migrations, backward-compatible deployment sequencing, feature flags for risky flows, canary or blue/green release where supported, and a tested rollback plan. Protect production operations with MFA, audited access and break-glass procedures.

## 8. Architecture decision records

Before implementation, record decisions for identity provider, payment/acquirer and merchant/agency model, cloud region/data transfer, hosting stack, search/maps, object storage, queue, support channel, availability strategy and settlement method. Each decision must document alternatives, owner, approval, operational cost, privacy/security impact and exit/export plan.
