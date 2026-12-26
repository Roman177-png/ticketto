# 0016 — Transactional outbox for payment confirmation

## Status
Accepted

## Context
Day 14 needs the Stripe webhook handler to be exactly-once in effect no matter how
many times Stripe retries a delivery, and needs whatever downstream consumes
"this order got paid" (ticket issuance, a later day) to not depend on that consumer
being up and fast *at the moment the webhook arrives*. The plan names this file
`0005-outbox-pattern.md`; `0005` is already taken (venue layout import), so — same
precedent as ADR 0012 — this is filed as `0016`, the next free number, with the
content the plan asked for.

## Decision
- **Webhook idempotency is a dedicated table (`ProcessedWebhookEvent`), not a cache
  key.** `(provider, provider_event_id)` is unique; recording an event is a plain
  `.create()` inside a nested `transaction.atomic()` block, and a `IntegrityError`
  (meaning this event id was already processed) is caught and treated as "nothing to
  do," not an error. A cache-based lock (the same `idempotent` decorator from Day 13)
  would also work, but Stripe's webhook retries can span hours after a transient
  failure — longer than it makes sense to hold anything in Redis with a TTL, and this
  table doubles as a permanent audit log of what Stripe actually sent.
- **The state change (`Payment.status`, `Order.status`) happens in the same database
  transaction as recording the event and writing the outbox row.** All three commit
  together or not at all — there is no window where the payment is marked succeeded
  but the outbox row enqueuing `order.paid` failed to write, or vice versa.
- **The outbox row is drained by a Celery beat task (`payments.drain_outbox`, every
  10s), not dispatched synchronously inside the webhook request.** The webhook
  handler's job is to get Stripe a fast `200` so it stops retrying; whatever ticket
  issuance (a later day) ends up doing to react to `OrderPaid` might be slow, might
  itself retry, and must not block or fail that response. `drain_outbox_task` looks up
  unprocessed `OutboxEvent` rows, calls `apps.common.events.dispatch` for each, and
  marks `processed_at` — the same `events.py` dispatcher every other app already uses,
  just fed from a durable queue instead of `transaction.on_commit`.
- **A late, successful payment on an order whose hold has already expired triggers an
  automatic refund**, not a successful order. `_handle_checkout_completed` checks the
  order's current status before committing to `PAID`: if it's no longer
  `awaiting_payment` (the Day-13 sweep already flipped it to `expired`, or the buyer
  cancelled), the payment is marked `refunded` instead, and the actual refund call to
  the gateway runs in `transaction.on_commit` — an external HTTP call has no business
  inside an open transaction, the same rule Day 9's email sending and Day 12's
  WebSocket broadcasts already follow in this codebase.
- **`PaymentGateway` is a `Protocol`** with `StripeCheckoutGateway` (real, lazy-imports
  `stripe` so the package is only touched when actually used) and `FakePaymentGateway`
  (in-memory, no network, no keys) — selected by `PAYMENT_GATEWAY_BACKEND`, which
  defaults to `"fake"` so the project runs end-to-end without any Stripe credentials.
  `FakePaymentGateway`'s webhook payloads are plain JSON with no real signature; the
  sentinel signature `"invalid"` is the only way to make it reject one, which is
  enough to test the signature-failure path without reimplementing HMAC.

## Consequences
- `drain_outbox_task` runs every 10s regardless of whether there's anything to drain —
  acceptable at this volume; a production deployment at real scale would want the
  webhook handler to also kick the task directly (`.delay()`) so paid orders don't
  wait up to 10s for their `OrderPaid` event, with the beat schedule staying as the
  belt-and-braces catch-up.
- `OutboxEvent.payload` is a bare `JSONField` keyed by `event_type` string rather than
  a typed table per event — fine for the one event type this day introduces
  (`order.paid`); revisit if the outbox grows enough event types that stringly-typed
  payloads become a real maintenance cost.
- The acceptance tests for this day are `test_webhook_is_idempotent_across_repeated_
  deliveries` / `test_webhook_endpoint_sent_three_times_has_one_effect` (same event id,
  3 deliveries, one `Payment` transition and one `OutboxEvent` row) and
  `test_payment_confirmed_after_the_hold_expired_is_refunded_automatically` (the
  plan's "payment after hold expiry → automatic refund" scenario).
