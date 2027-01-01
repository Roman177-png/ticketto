# 0025 — Unified ticket types and general admission purchase flow

## Status
Accepted

## Context
Seated events priced seats through `PriceTier` (a seat-level price label) and
general admission events priced whole sections through `GeneralAdmissionZone`,
a venue-level concept with its own inventory table
(`EventZoneInventory`). The two models didn't share a shape, so every feature
that needed to apply to both — per-order limits, sales windows, hidden/invite
only tiers — would have had to be built twice. GA capacity also lived on the
venue layout rather than the event, which made it impossible for the same
venue template to host a 200-person GA show one week and a 500-person one the
next without editing the layout itself.

This covers Produkt 4a: the ticket type unification, the general admission
purchase flow, per-buyer/per-order limits, and access codes for hidden
ticket types. Price phases (early-bird pricing), free events, recurring
event occurrences, and the quick-event wizard are deliberately out of scope
and tracked as Produkt 4b–4d.

## Decision
- **One `TicketType` model replaces `PriceTier` and `GeneralAdmissionZone`.**
  `capacity` is nullable: null means the type is seated and its real capacity
  is however many seats get assigned to it through `PriceAssignment`; a
  number makes it general admission, with `held`/`sold` counters on the row
  itself. There's no production data, so the rename was done by editing the
  existing initial migrations in place rather than layering a rename
  migration on top of a model nobody has deployed.
- **`PriceAssignment` drops its zone leg.** It used to point at either a seat
  or a zone; now it always points at a seat, since GA no longer needs a
  seat-level or zone-level assignment step — its capacity is the ticket
  type's own pool.
- **General admission holds mirror seat holds but by quantity.**
  `GeneralAdmissionHold` (event, ticket type, user, quantity, expiry) plays
  the same role as `SeatHold`. Concurrency is handled differently though:
  `hold_general_admission` takes `select_for_update()` on the `TicketType`
  row itself rather than a conditional `UPDATE … SET held = held + n`. The
  row lock already serializes every buyer of that ticket type for the
  duration of the hold check, so a plain read-modify-write is safe and a lot
  simpler to read than a conditional update would have been here.
- **`Order` gets a second, parallel hold reference.** `ga_hold` sits next to
  the existing `hold` (seat-based), both nullable, exactly one set per order.
  `checkout_order`, `cancel_order` and `expire_stale_orders` were generalized
  to treat whichever hold is present the same way rather than duplicating
  the order lifecycle for GA.
- **`OrderItem.seat` and `Ticket.seat` are now nullable.** A GA order creates
  one `OrderItem` row per unit purchased, same as a seated order creates one
  per seat, just with `seat=None` — this kept ticket issuance, PDF
  rendering and check-in untouched beyond handling the null case.
- **Limits are enforced inside the hold transaction, not as a separate
  check.** `per_order_limit` caps one call to `hold_general_admission`.
  `per_buyer_limit` sums the buyer's paid orders, pending orders and active
  holds for that ticket type — by account only. There is no guest checkout
  in this codebase, so an email-based limit for anonymous buyers wasn't
  implemented; that's a known gap rather than an oversight, and applies only
  if guest checkout is added later.
- **Access codes gate hidden ticket types, not the whole event.** A ticket
  type with `visibility=hidden` is excluded from the public event payload
  entirely; a new endpoint resolves a code to that one ticket type, with an
  optional `access_code_max_uses` tracked on the row so a code can be shared
  without being unlimited.
- **Venue layouts lose general admission zones entirely.** GA capacity is an
  event-level, per-ticket-type number now, not a venue-level one, so the
  venue editor only manages sections, rows and seats.

## Consequences
- Seated and GA events share one API surface (`ticket-types`,
  `ticket-types/{id}/seats` for seated, `ga-holds` for GA) instead of two
  parallel ones, which is what made per-buyer limits and access codes cheap
  to add for both at once.
- The public catalog's wire format for the seat map
  (`price_tier_id`/`price_tier_name`/`price_tier_color`) was left unchanged
  on purpose — it's consumed by the WebSocket client and renaming it was out
  of scope for what is otherwise an internal model rename.
- A venue template can no longer carry its own GA capacity; an organizer
  reusing a template for a GA event sets the capacity on the ticket type
  each time. Given GA capacity usually varies per show anyway, this was an
  acceptable trade.
