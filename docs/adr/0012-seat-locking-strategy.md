# 0012 — Seat hold locking: pessimistic, SKIP LOCKED

## Status
Accepted

## Context
Day 11 needs a hold step that lets exactly one buyer win a contested seat, holds it for
a fixed window, and releases it again — reliably under real concurrency, not just in
the common case. The plan names this file `0004-seat-locking-strategy.md`; by the time
this was written the repo's ADR sequence was already past 0004 (multi-tenant scoping),
so it is filed as 0012 instead — same content the plan asked for, correct sequential
number.

## Decision
- **Pessimistic row locking (`SELECT ... FOR UPDATE SKIP LOCKED`) on `EventSeat`**, not
  optimistic concurrency (version column + retry) or a Redis lock. A seat hold is a
  short, simple read-check-write on rows already in Postgres; adding a second system
  (Redis) as the source of truth for "is this seat free" would mean keeping two stores
  consistent under failure for no real gain. Optimistic locking would work but means
  every contended request retries at least once instead of failing fast — with
  `SKIP LOCKED`, a request that loses the race finds the row already locked by the
  winner, excludes it from its result set, and fails immediately instead of queuing
  behind the lock. `hold_seats` in `apps.inventory.services` is the only writer.
- `select_for_update(..., of=("self",))` is required, not optional: `EventSeat.hold` is
  a nullable FK, and `select_related("hold")` turns it into a `LEFT OUTER JOIN`.
  Postgres refuses `FOR UPDATE` on the nullable side of an outer join
  (`FeatureNotSupported`). Restricting the lock to `EventSeat` itself (`of=("self",)`)
  keeps the join for reading the hold's `expires_at` without trying to lock it too.
- **All-or-nothing**: `hold_seats` takes every requested seat id in one
  `@transaction.atomic` call. If the locked set doesn't cover every id (some were
  skip-locked away, already held, or sold), the whole call raises `SeatUnavailableError`
  and nothing is written — a buyer never ends up holding a partial selection.
- **Expiry is lazy first, swept second.** `hold_seats` flips any hold it finds expired
  among the rows it just locked back to available before checking availability, so a
  hold nobody else happened to touch doesn't block a new request just because Celery
  beat hasn't run yet. A periodic task (`inventory.release_expired_holds`, every 60s)
  is the belt-and-braces cleanup for holds nobody ever contests, so seat availability
  shown elsewhere (the public catalog, an eventual live seat map) doesn't stay wrong
  indefinitely.
- `max_tickets_per_person` is enforced inside the same locked transaction, counting the
  buyer's other active, non-expired holds for the event — checked after availability,
  so a request that would also fail on availability reports that first.

## Consequences
- A buyer-facing seat hold has no notion of "queue position" — a request either
  succeeds immediately or fails immediately. Acceptable for a 10-minute hold window;
  would need rethinking for a true virtual waiting room (a later day's "poczekalnia").
- `release_expired_holds` iterates one hold per transaction rather than one bulk
  `UPDATE`, to keep each lock held as briefly as possible and to let a failure on one
  stale hold not block the rest. At the volume a single event's hold table sees, this
  is not a performance concern.
- The concurrency test (`test_hold_seats_under_contention_exactly_one_succeeds`, 50
  threads against one seat, run 10 times) is the actual proof this holds under load. A
  future refactor of `hold_seats` must keep the `select_for_update(skip_locked=True)`
  shape or re-verify the property this test checks.
