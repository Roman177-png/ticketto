# 0020 — Ticket transfers, secondary market, and cancellation refunds

## Status
Accepted

## Context
Day 18 adds three related pieces: a buyer can hand a ticket to another
account, a buyer can resell a ticket through the platform at a capped price,
and an organizer cancelling an event triggers refunds for everyone who paid.

## Decision
- **A transfer is a reissue, not a new ticket.** `reissue_ticket_to` bumps
  `Ticket.version`, flips `owner`, and clears the PDF/email side-effect
  fields so a fresh PDF is generated for the new owner. The old QR stops
  verifying for free: `verify_ticket_qr` (Day 15) already rejects a mismatched
  `version` as `StaleTicketVersionError`, and the Day 16 check-in flow already
  treats that as a rejected scan. No new invalidation path was needed.
- **A resale purchase reuses the same reissue, not a fresh ticket.** Minting a
  second `Ticket` row for a seat that already has one would mean two valid
  QR codes for one seat. Instead `fulfill_resale_purchase` calls
  `reissue_ticket_to` on the existing ticket, transferring it to the buyer the
  same way a peer-to-peer transfer does.
- **`Order.kind` (`primary` / `resale`) decides who reacts to `OrderPaid`.**
  `OrderPaid` fires for every paid order. `apps.tickets`'s handler now skips
  normal issuance for a `resale` order (it would otherwise mint a duplicate
  ticket for an already-sold seat); `apps.resale`'s own handler for the same
  event only acts on `resale` orders. Neither app needs to know about the
  other beyond already depending on `apps.orders`.
- **Resale purchase goes through the existing checkout/payment pipeline
  unmodified.** `purchase_listing` creates an ordinary `Order` and `OrderItem`
  priced at the listing's resale price, with `hold=None` and its own
  `expires_at`. `checkout_order`, `start_payment` and the webhook handler
  don't assume a hold exists, so a resale order flows through them as-is.
  `expire_stale_orders` gained a second branch — `hold__isnull=True` and
  past `expires_at` — so an abandoned resale checkout still expires; a
  Celery-beat sweep (`release_stale_listings`) reverts the listing back to
  `LISTED` once that happens.
- **The price cap is checked against the ticket's own face value**
  (`order_item.unit_price_amount`), not some platform-wide limit — a listing
  above what the seller paid is rejected with a `ValidationError` naming the
  cap, so the UI can surface it directly.
- **Seller payout is a ledger entry, not a real transfer.** `Listing` records
  `seller_payout_amount` (price minus a flat 5% platform fee) and
  `payout_settled_at` when the resale settles. There's no Stripe Connect (or
  equivalent) integration behind it — paying sellers out for real is out of
  scope for a project running on the fake payment gateway.
- **Cancellation refunds fan out through domain events, the same way
  `OrderPaid` already does.** `transition_event` dispatches `EventCancelled`
  on commit; `apps.orders`'s handler lists every `PAID` order for the event
  and enqueues one `refund_single_order_task` per order, rather than looping
  over all of them in one task — a single failure only has to retry that one
  order, not restart the batch. Each task calls the idempotent
  `refund_order_after_event_cancellation`, which flips the order to
  `REFUNDED` and dispatches `OrderRefunded`. `apps.tickets` and
  `apps.payments` each register their own handler for `OrderRefunded` —
  revoking tickets and calling the payment gateway's refund respectively —
  mirroring how both already depend on `apps.orders` without depending on
  each other.
- **The refund report is built from `Order.status` alone**
  (`get_cancellation_refund_report`: counts of `PAID` vs `REFUNDED` for the
  event), not from `Payment.status`. It answers "how many orders still need
  refunding," which is the organizer-facing question; whether the gateway
  call itself has completed is a `Payment`-level concern the report doesn't
  need to surface.

## Consequences
- Transferring (or reselling) a ticket to someone without a Ticketo account
  isn't possible yet — `transfer_ticket` requires the recipient to already be
  registered, the same limitation already noted for organization invitations.
  An invite-and-register flow for a transfer recipient is a follow-up, not
  part of this day.
- A seller never actually receives their resale payout in this build; the
  recorded `seller_payout_amount` is informational only until a real payment
  gateway with payouts is wired in.
- The frontend doesn't have a checkout page yet for primary orders, so the
  resale "Buy" action on the public event page creates the order and reports
  its total, but can't carry a buyer through to payment — the same gap that
  already exists for a first-time primary purchase.
