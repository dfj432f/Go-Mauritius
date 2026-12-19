# Product requirements

**Status:** Proposed working specification · **Version:** 0.1 · **Date:** 19 December 2026

## 1. Product vision

Go Mauritius is a Mauritius-first marketplace for residents and international visitors to discover, compare and book verified accommodation, hotel day packages and local experiences. The customer promise is: **Book Mauritius with local confidence** — locally relevant choices, clear prices in Mauritian rupees, dependable availability, secure payment and accessible human support.

Go Mauritius should compete with the breadth and familiarity of global accommodation marketplaces and the local deal discovery of MariDeal. It must not claim that generic search, reviews or discounts are unique. Its defensible position is the quality of its local supplier network, reliable inventory, island-specific discovery and service recovery.

## 2. Audiences and jobs to be done

| Audience | Need |
| --- | --- |
| Mauritius residents | Find a fairly priced weekend, day pass or activity without searching multiple channels; understand resident eligibility and inclusions. |
| International visitors | Discover trusted stays and experiences by region, occasion and budget; understand what is included and how to get help. |
| Small local operators | Reach customers and manage listings, availability and bookings without needing a complex distribution stack. |
| Support and operations | Resolve booking, weather, fulfilment and refund cases with scoped access and a complete audit trail. |
| Finance | Reconcile captures, refunds, commissions and partner settlements to the cent. |

## 3. Differentiation requirements

- Search by district, village, region, dates, guests, budget and occasion; make local weekend and public-holiday collections.
- Make resident/visitor offers explicit, show eligibility and avoid collecting identity documents unless necessary. Do not infer residency from email/SMS verification.
- Offer assisted onboarding for licensed guesthouses, guides and independent operators. Track authorisation, contacts, inventory source and escalation path.
- Label reliable contracted inventory as instant confirmation only when it passes freshness and reconciliation rules. Otherwise say request-to-book, show the response deadline and explain when payment is due.
- Provide verified-partner status, post-fulfilment reviews, English/French support and clear weather/disruption assistance.
- Use Go Points only as a transparent, partner-funded/approved promotional reward; it is not cash or a stored-value wallet.
- Label paid placement if introduced. Do not make a lowest-price claim without verifying comparable terms.

## 4. MVP scope

### Launch scope

- Responsive, accessible English/French customer website; Mauritian Creole assistance and selected content when support capacity allows.
- Public browsing and search for stays, day packages and activities.
- Verified customer account before checkout; durable account/profile and booking history across devices.
- Server-priced quote, explicit availability and cancellation terms, short inventory hold, hosted payment checkout, booking status and voucher.
- Customer booking history, receipts, support/cancellation requests and points ledger.
- Partner portal for scoped listing, rate, capacity, blackout, booking and check-in management.
- Restricted operations tools for partner verification, support cases, moderation, refund workflow and audited overrides.
- MUR settlement baseline and Mauritius time-zone handling; show currency and any conversion clearly.

### Not in launch scope

Restaurants as a standalone category, spas, transport, full itinerary planning, channel-manager integrations without proven API access, open-ended stored balances, in-house card processing, and unverified instant inventory. Add categories only after booking quality and operations are proven.

## 5. Customer journey and behavior

1. Browse without an account; search and filter while retaining search criteria.
2. Open a listing that shows media rights-approved photos, location, capacity, inclusions/exclusions, total price, availability source, cancellation rules and support route.
3. Create or access an account before checkout. Confirm email with a short-lived, single-use link; phone remains optional until needed for a booking.
4. Review a server-calculated quote and immutable terms snapshot. Optionally reserve eligible points. Confirm policies and proceed to a bank-hosted payment page.
5. Show payment pending until the server verifies an authenticated provider event and order/amount/currency. Never treat a browser redirect as payment proof.
6. Show confirmed booking and voucher in the account even if email delivery fails. Make cancellation/refund status visible and explain next steps.
7. After fulfilment and checks, release eligible points. Show an append-only points history and expiry.

## 6. Functional requirements

| ID | Requirement | Acceptance outcome |
| --- | --- | --- |
| GM-PROD-01 | Browse and discover | Search by location, dates, guests, category and region; filter results; preserve criteria after sign-in. |
| GM-PROD-02 | Transparent listing | Detail view states inclusions, exclusions, capacity, final price, cancellation policy and instant vs request status. |
| GM-ACCT-01 | Persistent account | Verified customer can sign out and return from another device to the same bookings and points. |
| GM-ACCT-02 | Scoped identity | Customer reads only own records; partner staff only their organisation; support access is case-specific; staff actions are auditable. |
| GM-BOOK-01 | Safe inventory | Concurrent attempts for the final unit cannot oversell; expired/failed holds release capacity once. |
| GM-BOOK-02 | Idempotent checkout | Repeated checkout/payment requests return the same logical result and do not duplicate bookings or charges. |
| GM-PAY-01 | Verified payment | Delayed, duplicate, invalid or mismatched callbacks never create a false confirmation; ambiguous outcomes enter reconciliation. |
| GM-LOY-01 | Correct points | Earn, reserve, redeem, expire and reverse entries are idempotent and balance correctly after retries/refunds. |
| GM-OPS-01 | Recoverable operations | Support and finance can find the booking/payment state and resolve an ambiguous payment using an audit trail. |
| GM-A11Y-01 | Inclusive UX | Keyboard, visible focus, labels, contrast, status announcements and accessible errors meet WCAG 2.2 AA target. |

## 7. Non-functional targets (proposed, validate in pilot)

- 99.95% monthly availability objective for core booking service; measure externally and publish a meaningful status route.
- Browsing API p95 below 500 ms at agreed design load; mobile LCP <= 2.5 seconds at p75 where measured.
- Internal quote/hold write p95 below 1 second, excluding external supplier/payment calls.
- Test 1,000 active sessions, 200 requests/second sustained and a 600 requests/second burst using representative read/write ratios.
- Zero oversold units, duplicate charges or duplicate point credits in the defined concurrency/replay tests.
- Proposed recovery objectives: RTO 60 minutes and RPO 5 minutes; prove through restore and financial-event reconciliation drills.

Targets are not guarantees. Load model, measurement points, error budgets and alert thresholds must be approved and tuned against actual pilot demand and vendor limits.

## 8. Success measures

Define a metric owner, calculation and baseline during the pilot for search-to-book conversion, repeat bookings, active verified partners, inventory-error cancellations, checkout success, gross booking value, net commission, refund time, support resolution, points redemption, service availability and security incidents. Do not optimize conversion at the expense of informed consent, safe inventory or clear terms.

## 9. Product research and validation

Before locking the catalogue: interview residents and tourists; compare actual like-for-like offers and policies; interview 15–30 prospective pilot partners across regions; validate rates, blackout dates, capacity, cancellation terms, licensing/authorisation, settlement terms and escalation contacts. Test a mobile prototype with low-bandwidth and accessibility scenarios. Keep findings and decisions traceable to requirement IDs.
