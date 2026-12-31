# 0024 — Stripe Connect payouts, a buyer-facing service fee, and PL payment methods

## Status
Accepted

## Context
The platform targets the Polish market only, and the owner has no registered
business entity yet, so the platform itself must never hold or move ticket
money — only its own commission. Organizers need to receive their ticket
revenue directly, and buyers need BLIK and Przelewy24 alongside cards. On top
of that, the service fee shown to buyers needs its own, auditable breakdown:
a flat per-ticket platform commission plus a markup meant to cover the actual
cost of payment processing, with the real processor cost and the resulting
margin recorded once a payment settles.

This covers Produkt 2 (Connect + payouts) in full, the payment-method slice
of Produkt 3 (BLIK/Przelewy24; guest checkout is not part of this pass), and
a correction to Produkt 1's fee model that replaced the flat 5% rate from Day
9. All three were implemented together because they share one money path —
the checkout session amount, the destination charge, and the application fee
are the same numbers whichever of the three plans they're filed under.

## Decision
- **New `apps.billing` app owns the fee formula, nothing else.** A single
  `PlatformFeeSettings` row (commission per ticket + markup percent) is edited
  through Django admin — the only Django admin registration in the project —
  since there is no platform backoffice yet (Produkt 11). `calculate_service_fee`
  is a pure function: callers that need it for many line items at once (the
  seat map, the public catalog list) pass a pre-fetched `settings_row` to avoid
  a query per seat or per event.
- **`get_fee_settings` never raises.** It falls back to the model's own field
  defaults (unsaved) if no row exists. This isn't just defensive: Django's
  `transaction=True` tests flush every table between tests, including rows a
  migration seeded, so a selector that assumed the row always exists broke a
  handful of unrelated payment tests that happened to run after one.
- **The fee is visible before checkout, not added at the end.** The catalog's
  public serializers and the buyer seat map's websocket snapshot both carry a
  `total_price_amount` alongside the raw price — computed with the same
  function, so the number a buyer sees on the event card matches what they're
  charged. A free ticket (price 0) always carries a zero fee, regardless of
  the flat per-ticket commission, instead of charging a fee on a free event.
- **Order stores the fee breakdown, Payment stores the outcome.**
  `platform_commission_amount` and `payment_markup_amount` are fixed at
  `checkout_order` time (same point the old flat rate was computed). Once the
  webhook confirms the charge, `_record_processor_fee` reads Stripe's balance
  transaction for the actual processor fee and writes `processor_fee_amount`
  and `margin_amount = service_fee - processor_fee` onto the `Payment`. A
  proper margin report belongs to the backoffice Produkt 11 will add; for now
  the numbers exist on the model, queryable directly.
- **Money flows as a Stripe destination charge.** The buyer is charged
  ticket price + service fee in one Checkout Session; `application_fee_amount`
  equals the service fee and stays with the platform account; the rest is
  transferred straight to the organizer's connected account. The platform
  never touches the ticket revenue, only its own fee — which is exactly what
  not having a registered business requires.
- **Organizers onboard through Stripe's own hosted flow (Express accounts),**
  not a form in this app. `Organization` only stores `stripe_account_id`,
  `charges_enabled`, `payouts_enabled` — never bank details. A `POST
  .../connect/onboarding/` creates the Express account on first call and
  returns Stripe's account-link URL; the existing webhook endpoint now also
  handles `account.updated` by looking the organization up by
  `stripe_account_id` and re-reading its status from Stripe, rather than
  trusting whatever the event payload says.
- **Going on sale is gated on a connected, charges-enabled account — except
  when `PAYMENT_GATEWAY_BACKEND=fake`.** Gating it unconditionally would have
  broken every existing fixture and test that publishes an event straight to
  `on_sale` without ever touching Stripe. The gate is a production safeguard,
  not a test-mode one; `FakePaymentGateway.create_connect_account` still
  starts a fake account in the same "not yet enabled" state a real Express
  account would, so the gate itself has test coverage.
- **BLIK and Przelewy24 are offered unconditionally**, not branched on
  currency, since this platform is Polish-only by decision — see the user's
  own framing: it's "only for Polish [customers] for now."
- **Refunds reverse the application fee too** (`refund_application_fee=True`),
  so a full refund also returns the platform's cut rather than leaving it
  stranded on the platform account while the customer gets their ticket price
  back from the organizer's side.

## Consequences
- Guest checkout, Stripe Connect verification UX polish, and a real margin
  report are explicitly out of scope here; they belong to Produkt 3's guest
  flow and Produkt 11's backoffice respectively.
- `apps.organizations.services` now imports `apps.payments.gateway` at module
  level (for Connect account calls); `apps.payments.services` only reaches
  into `apps.organizations` lazily, inside the webhook handler, to avoid a
  circular import at module load time.
- The old flat 5% `SERVICE_FEE_RATE` is gone; every order built against it in
  existing tests was rebuilt around the new formula (1 zl/ticket + 1.9% of the
  subtotal, by default).
