# 0015 — Order lifecycle, discount codes and idempotent checkout

## Status
Accepted

## Context
Day 13 needs an `Order`/`OrderItem` model that sits between a seat hold (day 11) and
payment (day 14), carries a price snapshot, applies optional discount codes under
real concurrency, and makes checkout safe to retry.

## Decision
- **An order is created from an existing, active `SeatHold`**, one order per hold
  (`Order.hold` is a `OneToOneField`). This keeps order creation from duplicating the
  seat-locking logic `hold_seats` already owns: by the time an order exists, the seats
  behind it are already exclusively held. `create_order_from_hold` snapshots each held
  seat's current `PriceTier` price onto an `OrderItem` row, so a later price change on
  the event can never retroactively change what an existing order owes.
- **General-admission checkout is out of scope for this day.** GA zones
  (`EventZoneInventory`) have a capacity/sold counter from day 6 but no hold step was
  ever built for them (unlike seats, which got one on day 11) — there is nothing yet
  to create a GA order *from*. Adding one now would mean inventing a GA hold mechanism
  the plan never asked for. Orders are seat-only until that exists.
- **Status machine**: `pending → awaiting_payment → paid | expired | cancelled`, plus
  `refunded` reserved for day 14's payment/refund flow. `pending` is "created, nothing
  confirmed yet" (discount codes can still be applied); `checkout_order` is the one
  transition into `awaiting_payment`, and is where the service fee gets computed and
  locked in. Nothing in this day's code can reach `paid` — that is day 14's job once a
  `PaymentGateway` exists.
- **Discount codes use the same conditional-`UPDATE` pattern as the inventory app's
  `F()` counters**: `DiscountCode.objects.filter(id=..., used_count__lt=F("max_uses"))
  .update(used_count=F("used_count") + 1)`. Zero rows updated means the code's limit
  was already hit, and the caller gets `ConflictError`. This is a single atomic
  statement, not a locked read-then-write, so it needs no `select_for_update` and
  scales the same way under contention as Postgres's own row-level `UPDATE` locking.
- **Checkout's hold-expiry check commits before it raises.** `checkout_order` is not a
  single `@transaction.atomic` function: if a hold turns out to be stale, the order is
  flipped to `expired` and saved *inside its own `with transaction.atomic():` block*,
  which exits (and commits) before `ConflictError` is raised outside it. Wrapping the
  whole function in one atomic block would mean Postgres aborts the entire transaction
  when the exception propagates, silently rolling back the very save meant to record
  the expiry — a mistake that is easy to make and was caught by the test that
  checks the order's status *after* catching the raised error, not just the error
  itself.
- **Idempotency-Key is a view-method decorator (`apps.common.idempotency.idempotent`),
  not middleware.** It only matters for specific POST endpoints (order creation,
  checkout) that have real side effects and a real chance of being retried by a flaky
  client; wrapping every POST in the project would mean reasoning about replay safety
  for endpoints that don't need it. The lock itself is `cache.add`, which is atomic at
  the Redis level: two requests racing on the same key can't both pass the lock and
  run the view body twice. The stored response (status + body) is replayed verbatim
  for 24h; a bare lock with no stored response would only prevent double-execution,
  not give the retrying client back the same answer the first request got.

## Consequences
- Switching a discount code's currency after it has already been used by a `fixed`
  order would leave old orders' snapshotted amounts inconsistent with a freshly-applied
  one — acceptable since `DiscountCode` rows are not currently editable after creation.
- A buyer can apply at most one discount code per order (`apply_discount_code` rejects
  a second call outright) — simpler than deciding how to unwind a previously-applied
  code's `used_count`, and not something the plan's acceptance criteria require.
- `expire_stale_orders` (Celery beat, 60s) is the only thing that moves a `pending` or
  `awaiting_payment` order to `expired` once its hold is gone; nothing currently
  notifies the buyer this happened client-side (no WebSocket push for order state,
  unlike the seat map). Worth revisiting once a checkout UI exists.
- The discount-code race test (`test_discount_code_race_allows_exactly_one_use`, 20
  threads against a `max_uses=1` code) and the idempotency tests (same key replayed,
  concurrent requests with the same key) are the acceptance proof for this day.
