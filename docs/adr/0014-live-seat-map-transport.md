# 14. Live seat map transport

## Status

Accepted

## Context

Day 12 needs a buyer-facing seat map where one shopper holding a seat is reflected, within
the same second, in every other browser looking at the same event. Polling the REST catalog
endpoint would work but either lags noticeably or hammers the backend; the plan calls for
Django Channels over a Redis channel layer instead.

## Decision

- **Transport:** one Channels consumer, `apps.realtime.consumers.SeatMapConsumer`, at
  `ws://.../ws/events/<event_id>/seats/`. On connect it joins a per-event group
  (`seatmap.<event_id>`) and immediately sends a full `seat.snapshot` (every seat's
  coordinates, tier, price and current status) built from the same selector a REST endpoint
  would use (`apps.inventory.selectors.list_public_seat_map`). After that it only relays
  `seat.update` messages — small diffs (`seat_id`, new `status`) — pushed into the group.
- **Why no separate REST endpoint:** the socket already has to send a full snapshot on
  connect for the reconnect-with-refetch requirement, so a parallel `GET` endpoint serving
  the same selector would be pure duplication for no gain — the frontend's first paint comes
  from the snapshot message instead.
- **Auth:** `apps.realtime.middleware.JWTAuthMiddleware` reads an optional `?token=` access
  token and attaches the matching user to the scope, but never rejects the connection. The
  seat map is public to *view* (like the rest of the catalog); only the REST
  `POST /seat-holds/` call (already authenticated, from Day 11) can actually change
  anything. A per-user channel is not needed yet — it becomes relevant once checkout (Day 13)
  wants to push order status to a specific buyer, at which point this middleware is reused
  rather than rebuilt.
- **Event flow:** `apps.inventory.services` already runs `transaction.on_commit` dispatches
  through the Day-10 domain-event bus (`apps.common.events`). Day 12 adds one more event,
  `apps.inventory.events.EventSeatsChanged` (event id + a list of seat/status pairs), fired
  from `hold_seats`, `release_hold` and the expiry sweep. `apps.realtime` is the only
  subscriber: its handler forwards the event to the channel layer group with
  `async_to_sync(channel_layer.group_send)`. Inventory has no idea Channels exists; realtime
  has no idea how a hold is computed. This mirrors the Day-10 catalog-cache wiring exactly.
- **Channel layer:** `channels_redis`, pointed at a third Redis logical database
  (`CHANNEL_REDIS_URL`, db 2) to keep it separate from Celery's broker (db 0) and the HTTP
  cache (db 1). Tests use `channels.layers.InMemoryChannelLayer` — no real Redis needed, and
  deterministic.

## Consequences

- Two browser tabs on the same event genuinely see the same seat flip from available to
  held within one message round trip; this is exercised directly in
  `apps/realtime/tests/test_consumers.py` with two concurrent `WebsocketCommunicator`s.
- The frontend's `useSeatMapSocket` hook reconnects with exponential backoff and relies on
  the server resending a full snapshot on every connect, so a dropped connection can never
  leave a client holding a stale picture of the map.
- General-admission zones are out of scope for this transport, consistent with the Day 11
  deviation — only numbered `EventSeat` rows are broadcast. Zone sell-through would need its
  own, much coarser signal (a running counter, not per-seat events) if added later.
