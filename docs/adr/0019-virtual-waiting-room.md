# 0019 — Virtual waiting room

## Status
Accepted

## Context
Day 17 adds an optional pre-sale queue for high-demand on-sales: instead of
everyone hitting the seat map and the hold endpoint at once, an organizer can
turn on a waiting room for an event, and buyers are let in at a controlled pace
with their position shown live.

## Decision
- **Queue state lives in Redis, not Postgres.** A sorted set per event
  (`wr:{event_id}:queue`, score = join time) gives FIFO ordering and O(log n)
  position lookups for free, and the whole thing is inherently short-lived —
  there's nothing here worth a durable table. Only the *configuration*
  (enabled, admit rate) is a real model (`WaitingRoomConfig`), since an
  organizer's choice to turn it on has to survive a Redis restart.
- **A dedicated Redis database (`WAITINGROOM_REDIS_URL`, db 3)**, the same
  pattern as the cache and channel layer already each getting their own db
  number on the same Redis instance — keeps this app's keys out of the Celery
  broker's and makes a `FLUSHDB` in tests safe.
- **Joining is idempotent via `ZADD NX`.** A user who already has a spot —
  another tab, a page refresh, a WebSocket reconnect — keeps their original
  position instead of being pushed to the back; this is the "one spot per
  person" protection the plan asks for, and it falls out of the data structure
  rather than needing separate bookkeeping.
- **Admission is a leaky bucket, not a flat "admit N every tick."** The Celery
  beat task (`waitingroom.admit_next_batch`, every 5s) credits each enabled
  event's bucket by `admit_rate_per_minute * 5 / 60` and only admits
  `floor(credit)` people, carrying the fractional remainder to the next tick.
  A flat "admit N per tick" would either round down and under-admit at low
  rates, or round up and blow through the configured pace — the bucket gets
  the average rate right over time without either.
- **The access token is an opaque, server-held secret, not a signed claim.**
  Unlike the ticket QR codes (Day 15), there's no offline-verification
  requirement here — the hold endpoint always has a live connection to check
  against — so a `secrets.token_urlsafe()` stored in Redis with a TTL
  (`wr:{event_id}:admit:{user_id}`) is simpler than minting and verifying a
  signed token, and just as secure since it's never checked client-side.
- **The hold endpoint (`SeatHoldListCreateView`) enforces the gate**, not
  `hold_seats` itself: `apps.waitingroom.require_access` raises
  `PermissionDeniedError` (→ 403) before `hold_seats` runs if the event's
  waiting room is on and the caller's token doesn't check out. When the
  waiting room is off for an event, this is a no-op — existing flows for every
  other event are untouched.
- **The WebSocket pushes a position refresh, not a public broadcast.** Unlike
  the seat map (Day 12), where every client wants the same shared state, a
  queue position is per-user — broadcasting everyone's position to everyone
  would leak who else is waiting. Instead, `admit_next_batch` fires a
  `WaitingRoomAdvanced` domain event once per tick that actually admitted
  someone; `apps.realtime`'s handler sends a bare "something changed" signal to
  the event's group, and each connected `WaitingRoomConsumer` reacts by
  recomputing and sending back only its own user's position. This follows the
  same domain-event-to-channel-group wiring Day 12 set up for seat updates.
- **No seat holds without a live connection to the waiting room's own state**:
  the buyer-facing seat map page calls the same `join_queue` read (via
  `GET .../waiting-room/`) on mount and redirects to the waiting room page if
  the event isn't admitting yet, so a direct link to the seat map can't skip
  the line.

## Consequences
- Queue position is lost if Redis's db 3 is flushed or the instance restarts —
  acceptable for a feature that's inherently about the next few minutes of an
  on-sale, not something to reconstruct from scratch.
- The access token's 15-minute TTL is longer than a seat hold's default 10
  minutes, intentionally, so a slow buyer doesn't lose their place in line
  purely from the token expiring before they finish picking seats; the seat
  hold's own expiry is still the real time pressure.
- First-come-first-served is judged by when `join_queue` first ran for a user,
  which is also when they loaded the page — a user who refreshes before ever
  joining doesn't lose a place they never had, but one navigating away from an
  already-open waiting room tab and back doesn't lose theirs either, since the
  `ZADD NX` is a no-op on a second join.
