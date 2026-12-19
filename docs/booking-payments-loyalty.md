# Booking, payments and Go Points

**Status:** Proposed policy and engineering behavior. Commercial, legal, accounting and provider approval is required before real transactions.

**Prototype status:** The local API supports a sample-inventory hold and customer-scoped booking/points reads. It has no provider integration, payment capture, booking fulfillment or points earning/redeeming. Its sample inventory is not contracted availability. Payment endpoints return `503 payment_provider_not_configured`; no charge is attempted.

## 1. Inventory and reservation lifecycle

Treat inventory as authoritative. Accommodation consumes room-night capacity; day passes and activities consume date/time-slot capacity. Use a transaction, atomic decrement or row lock and a unique booking/idempotency key to prevent overselling.

| State | Required behavior |
| --- | --- |
| Quoted | Calculate price, taxes, inclusions and policy on the server; display MUR, quote expiry and availability conditions. |
| Held | In a database transaction, reserve capacity once for a proposed 10-minute hold. |
| Payment pending | Create a unique provider attempt with an idempotency key. Show pending, never confirmed. |
| Confirmed | Verify provider event server-side and match order, amount, currency and booking; commit inventory, reference and voucher. |
| Completed | Partner fulfilment or scheduled reconciliation confirms service; eligible rewards vest after applicable checks. |
| Cancelled/expired | Release unconsumed capacity once; apply recorded cancellation policy and start eligible refund. |
| Refunded/disputed | Track financial state separately; apply disclosed points reversals/restoration policy. |

Persist immutable snapshots of quoted price, taxes, terms, cancellation policy, currency, dates, guests and offer data with the reservation. Every transition is validated and auditable. Repeated requests return the same logical outcome.

### Expired hold / late payment

If payment arrives after hold expiry, do not blindly confirm. Reconcile with the provider and attempt to reacquire inventory atomically. If capacity is unavailable, do not confirm; refund or offer an alternative only with customer consent. Keep the case visible to support and finance until resolved.

### Partner inventory

Launch with contracted allotments or partner-maintained calendars. A stale or untrustworthy availability feed must disable instant sales. Request-to-book needs a response deadline, explicit payment timing and expiry behavior. Channel-manager integration follows only after access and synchronization tests.

### Voucher

Issue an opaque, non-guessable reference or signed QR. Validation is authenticated and partner-scoped; double redemption is rejected and audited. Booking confirmation remains available in the customer account if email delivery fails.

## 2. Payment approach and controls

Prefer bank-hosted checkout so card data is entered directly with the approved payment provider. MCB advertises hosted e-commerce solutions; online acceptance, merchant eligibility, API/sandbox, fees, settlement and refunds must be confirmed contractually. Do not assume an in-store QR product is a web payment integration. Evaluate other local methods only through an approved compatible online provider.

- Never store full card number, CVV or payment credentials; do not put them in logs, analytics or support attachments.
- Use provider tokens/references, signed webhooks, replay prevention, unique provider event IDs and idempotent processing.
- Verify payment state server-side; match booking, order, amount and currency against the trusted quote.
- Record amount in integer minor units, currency, provider reference, idempotency key, state and timestamps.
- Support delayed, duplicate, out-of-order, invalid-signature, timeout and mismatched webhook outcomes through explicit reconciliation, not success-shaped fallbacks.
- Confirm PCI DSS scope with the acquirer/provider; hosted checkout does not automatically remove all merchant obligations.

Before collecting funds, obtain legal, bank and accounting approval for merchant-of-record vs agency model, customer invoicing, VAT, settlement, chargebacks and any payment-service licensing obligation. Prefer an approved marketplace settlement arrangement over an unlicensed stored-value wallet.

## 3. Refunds and partner settlement

Support validates booking facts and applicable terms. Finance approves exceptional/high-value cases using a threshold and second-person approval set before launch. Process refunds to the original payment method; show pending until provider-confirmed. Reconcile captures, provider fees, refunds, disputes, booking ledger and bank deposits daily. Produce partner statements with gross sale, commission, adjustments and net payable. Every manual override needs reason, actor, approver, timestamp and before/after state.

## 4. Proposed Go Points rules

Points are a promotional discount, not withdrawable money. Consumer terms, funding, accounting treatment, expiry, refund handling and fraud controls require approval before release.

| Rule | Proposed configuration |
| --- | --- |
| Earn | 1 point per Rs 100 of eligible paid amount after discounts; round down. |
| Value | 1 point = Rs 1 future discount. A Rs 5,000 eligible completed booking earns 50 points (Rs 50). |
| Vest | Pending on payment; available after fulfilment and applicable dispute/cancellation checks. |
| Redeem | Minimum 50 available points; cap at 20% of eligible booking amount; cannot exceed amount due. |
| Expire | 12 months after vesting; notify ahead of expiry and disclose conditions. |
| Refund | Reverse earned points proportionally; restore redeemed points for eligible refunds under disclosed expiry rules. |

Keep append-only entries with customer, booking, event type, signed delta, timestamp, expiry, source event and reason. A unique source-event key prevents duplicate credits. Reserve points during checkout; consume only on confirmed payment and release on expiry/failure. Prevent negative spendable balance. Reverse with compensating entries; never silently edit history. Define a disclosed policy for already-spent points on a refund and flag suspicious referrals/account farming for review.

### Required loyalty tests

Test a Rs 5,000 purchase, partial and full refunds, expired hold, concurrent redemptions, duplicate webhook, expiry, repeated event and manual correction. Balances must converge identically after retries; a customer can inspect history and next expiry.

## 5. Essential integrity scenarios

- Two customers compete for final room/slot; exactly one succeeds.
- Browser claims payment success but provider has no capture; booking remains unconfirmed.
- Provider capture arrives late/duplicated/out of order; one booking/charge outcome and a reconciliation record.
- Refund partially succeeds or times out; status remains pending until verified.
- Hold expires while payment is in flight; inventory is safely reacquired or refund/consent path is used.
- Partner or customer retries a check-in; second redemption fails.
- Customer retries point reservation/release; ledger has no duplicate or negative spendable balance.
