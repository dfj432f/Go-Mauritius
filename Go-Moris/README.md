# Go Mauritius

Go Mauritius is a responsive travel-booking website starter for discovering stays and sample accommodation deals around Mauritius. It includes a searchable homepage, a deals page, interactive deal details, demo account registration/sign-in, and a booking-request flow backed by a local API.

## Run locally

Requirements: Python 3.10 or newer. No third-party packages are needed.

```bash
python3 server.py
```

Open [http://localhost:8000](http://localhost:8000) in your browser. Set `PORT` to use another port.

## Included

- Responsive landing page with destination search and featured stays
- Dedicated deals listing and deal-detail pages; dates and guest count update the sample quote
- Create-account and sign-in forms with salted PBKDF2 password hashes and HTTP-only session cookies
- Booking-request dialog with input validation
- SQLite storage for demo accounts, sessions, and booking requests with server-calculated sample estimates in `.data/bookings.sqlite3`

## API

- `GET /api/health` — service status
- `GET /api/stays?destination=Grand%20Baie&guests=2` — search stays
- `GET /api/stays/<stay-id>` — retrieve a stay and its sample offer
- `GET /api/deals` — list sample deals
- `GET /api/session` — current demo account
- `POST /api/register` — create a demo account
- `POST /api/login` and `POST /api/logout` — start or end a demo account session
- `POST /api/bookings` — save a booking request

The listings, deal discounts, prices, and availability are illustrative. Booking requests are saved locally and are not confirmed reservations; account and session data is also stored only on this machine. This is a development starter, not a production booking service: configure HTTPS, real inventory and prices, account recovery, email notifications, operational security, deployment, and payment processing before inviting real customers.
