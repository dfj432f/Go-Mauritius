# Local backend and API

The Python backend is an executable development foundation for the customer website. It uses only Python's standard library and SQLite; it is **not production-ready**. It does not provide partner/admin consoles, real contracted inventory, payment capture, booking fulfillment, refunds, settlement, password recovery, or points earning/redemption.

## Run and test

From the repository root:

```sh
python3 server.py
```

Then open `http://127.0.0.1:8000`. The default database file is `data/go-mauritius.sqlite3`; override it with `GM_DATABASE_PATH`. Python 3.10+ is required. Run API tests with `python3 -m unittest discover -s tests -v`.

In development, registration returns a **development-only** email verification link in the API response and logs it to the server terminal. Never enable this behavior in production. Production requires `GM_ENV=production`, `GM_PUBLIC_BASE_URL` set to the HTTPS website origin, and SMTP settings:

```text
GM_ENV=production
GM_PUBLIC_BASE_URL=https://your-domain.example
GM_SMTP_HOST=...
GM_SMTP_PORT=587
GM_SMTP_FROM=...
GM_SMTP_USERNAME=...
GM_SMTP_PASSWORD=...
GM_SMTP_TLS=starttls  # or ssl
GM_DATABASE_PATH=/absolute/path/to/persistent/database.sqlite3
```

Production cookies are marked `Secure`; TLS termination, a hardened reverse proxy, firewalling, durable managed database/backups, monitoring and security review are not included in this server. Do not expose the development server directly to the internet.

## Authentication and browser protections

- `GET /api/v1/session` returns the current account and a CSRF token, and sets a same-site CSRF cookie.
- `POST /api/v1/auth/register` creates a durable account, starts a session and sends a short-lived single-use email verification link.
- `POST /api/v1/auth/login` authenticates with a generic failure message and rate-limited attempts.
- `POST /api/v1/auth/logout` revokes the current session and clears cookies.
- `POST /api/v1/auth/verify` consumes the single-use token; `POST /api/v1/auth/verify/resend` sends a replacement to the authenticated user.
- Session cookies are `HttpOnly`, `SameSite=Lax`, path-scoped and seven days in the local prototype. Distinct devices may keep independent sessions.
- All state-changing browser requests must send the readable CSRF cookie in `X-CSRF-Token`; requests with a mismatched `Origin` are rejected. There is no cross-origin API allowance.
- Passwords use salted scrypt hashes. Session and verification tokens are random, stored as SHA-256 digests and expire.

## Catalogue and customer APIs

| Method and path | Access | Behavior |
| --- | --- | --- |
| `GET /api/v1/listings` | Public | Returns sample offers; supports `q`, `region`, `category` filters. |
| `GET /api/v1/me` | Customer | Returns only the authenticated account. |
| `GET /api/v1/me/bookings` | Customer | Returns only that customer's holds/bookings and expires elapsed holds. |
| `GET /api/v1/me/points` | Customer | Returns that customer's ledger and available balance; sample ledger starts empty. |
| `POST /api/v1/bookings` | Verified customer | Creates a 10-minute sample inventory hold. Requires JSON `{ "listing_id": "...", "service_date": "YYYY-MM-DD", "quantity": 1 }` and an `Idempotency-Key` header. Amounts are server-calculated using sample visitor prices in MUR. |
| `POST /api/v1/bookings/{id}/cancel` | Booking owner | Cancels and releases an unpaid active hold. Cross-customer access returns not found. |
| `POST /api/v1/bookings/{id}/payment` | Authenticated customer | Returns `503 payment_provider_not_configured`; no payment is attempted. |

JSON errors have a stable `error.code` and plain-language `error.message`; server failures include a request ID. Booking creation serializes inventory changes in a SQLite write transaction, rejects overselling and returns the same booking for a repeated matching idempotency key. A key reused with different booking input returns conflict.

## Data and prototype boundaries

`data/listings.json` is the development catalogue source. Each sample's `capacity` is a demo value used when a date's inventory row is first created; it is not partner-supplied stock. The pricing unit is simplified and treats `quantity` as units, so accommodation date ranges, guest composition, taxes, fees, discount/points reservations and immutable policy snapshots still need implementation.

Email verification uses configured SMTP outside development. Email delivery failure is surfaced; the account remains unverified and can request a resend after sign-in. Registration and login do not assert residency. Resident prices shown in the public preview are illustrative only and are not used to calculate backend booking amounts.

## Required next backend milestones

1. Replace local SQLite and the built-in HTTP server with a managed database and production ASGI/API stack behind TLS/WAF; add migrations, backups, restore drills, monitoring and deployment controls.
2. Select managed identity or complete reviewed account recovery, passkeys/MFA, session management and notification flows.
3. Implement partner/admin roles and tenant authorization, listing moderation, real contracted inventory and audited staff operations.
4. Finalize listing/quote/booking schemas, date-range inventory, taxes/fees, cancellation snapshots, fulfilment and voucher redemption.
5. Integrate an approved hosted payment provider and signed/replay-protected webhooks, refunds, daily reconciliation and settlements before any real-money booking.
6. Add a complete append-only Go Points earn/reserve/redeem/expire/reverse workflow, accounting controls and finance approval.
7. Conduct independent security review and load/failover tests against the approved production targets before launch.
