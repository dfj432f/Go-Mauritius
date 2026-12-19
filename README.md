
# Go Mauritius

Go Mauritius is a proposed Mauritius-first marketplace for stays, hotel day packages and local experiences. Its goal is to help residents and international visitors discover and book with confidence through locally relevant choices, transparent prices, verified partners and responsive support.

The website and API are an **early development prototype**, not a production marketplace. Sample listings, prices and inventory are illustrative. Persistent customer accounts, email verification, login/logout, catalogue APIs, short inventory holds and customer-scoped booking/points reads are implemented. Payment, partner operations, real inventory, settlement and production deployment are not.

## Documentation

Start with [`docs/README.md`](docs/README.md) for the documentation map, working process and change-control rules.

| Document | Purpose |
| --- | --- |
| [Product requirements](docs/product-requirements.md) | Audience, positioning, MVP scope, experience, requirements and success measures |
| [System architecture](docs/architecture.md) | Proposed application, data boundaries, deployment and reliability design |
| [Booking, payments and Go Points](docs/booking-payments-loyalty.md) | Inventory, booking states, payment/refund controls and rewards ledger |
| [Security and privacy](docs/security-privacy.md) | Threats, access controls, privacy, verification and incident readiness |
| [Delivery and operations](docs/delivery-operations.md) | Engineering workflow, test strategy, operating ownership and staged delivery |
| [Launch readiness](docs/launch-readiness.md) | Evidence-based go/no-go checklist and open decisions |
| [Backend API](docs/backend-api.md) | Current local API, security behavior, limitations and setup |

## Product principles

- **Local relevance:** discovery by region, district, village, occasion and realistic budget; visibility for licensed small operators.
- **Trust through clarity:** distinguish instant confirmation from request-to-book, show total prices and conditions, and verify partners.
- **One account, durable history:** customers can return across devices to find bookings, receipts and their points ledger.
- **Safe by design:** inventory and payment state are verified server-side; access is scoped; payment credentials are not stored by Go Mauritius.
- **Honest resilience:** design to prevent foreseeable failures, contain incidents and recover. No website can be promised immune to cyberattacks or outages.

## Run locally

Python 3.10+ is required; the backend uses only the Python standard library.

```sh
python3 server.py
```

Open `http://127.0.0.1:8000`. The development SQLite database is created at `data/go-mauritius.sqlite3`. Registration displays a local-only verification link; production email verification requires SMTP configuration. Run the backend tests with:

```sh
python3 -m unittest discover -s tests -v
```

## Current prototype

The responsive English/French discovery experience loads listings from the local API and includes working account registration, sign-in, session persistence and sign-out. Verified users can create short-lived inventory holds through the API. Payment requests return an explicit unavailable response and take no money. Do not serve the site by opening `index.html` directly; run `server.py` so browser requests reach the API.

## Status

All product policies, targets, technology recommendations, commercial terms and vendor choices in this repository are proposals until approved. The built-in `http.server`/SQLite backend is for local development and is not production-hardened or a substitute for a managed identity provider, PostgreSQL, reverse proxy, WAF, monitoring, backups or independent security review. Legal, licensing, payment, privacy and security readiness are conditions of a real-money launch.
