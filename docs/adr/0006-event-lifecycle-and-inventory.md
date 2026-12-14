# 0006 — Event lifecycle as an explicit transition table, inventory as its own app

## Status
Accepted

## Context
An `Event` moves through `draft -> published -> on_sale -> sold_out -> finished`, with
`cancelled` reachable from any non-terminal state. Once it goes on sale, each physical
seat in its venue (and each general-admission zone) needs its own per-event sellable
record, since the same venue is reused by many events and a seat's availability is
always scoped to one event, not to the venue itself.

Two design questions: how to make illegal status changes impossible to express by
accident, and which app owns the per-event seat/zone inventory — `apps.events` itself,
or the `apps.inventory` skeleton already scaffolded on Day 1.

## Decision
- `Event.Status` transitions are declared once, as a dict of `{from_status: {allowed
  to_statuses}}`, in `apps.events.services.ALLOWED_TRANSITIONS`. `transition_event`
  is the only way to change `Event.status`; it looks up the current status in that
  table and raises `ConflictError` (409) if the requested transition isn't listed.
  There's no separate "is this transition valid" check scattered across views — the
  table *is* the state machine.
- Inventory (`EventSeat`, `EventZoneInventory`) lives in `apps.inventory`, not
  `apps.events`, since it's a distinct concern that will grow its own logic (holds,
  concurrency-safe status changes) from Day 11 onward — keeping it separate now avoids
  a later split. `apps.inventory.models` imports `apps.events.models.Event` for the FK,
  the same direct-model-import pattern already used for `Venue.organization` and
  `Event.venue`; `apps.inventory.services.generate_event_inventory` reads the venue's
  seats/zones through `apps.venues.selectors`, never through raw queries into another
  app's tables.
- Inventory generation is triggered from `transition_event` itself, only on the
  `draft -> published` transition, dispatched via `transaction.on_commit` into the
  Celery task `inventory.generate_event_inventory` (idempotent: looks the event up by
  id, no-ops if it's gone). Generation is a full replace, same reasoning as the Day 5
  venue layout import (ADR 0005): at `published` there are no sales yet, so there is
  nothing to merge against, and every seat is inserted with one `bulk_create` call.
- Seat/zone price assignment is one join table, `PriceAssignment(event, price_tier,
  seat|zone)`, with a check constraint enforcing exactly one of `seat`/`zone` is set and
  partial unique constraints so a seat or zone has at most one tier per event. This
  avoids two near-identical tables for what's conceptually the same relationship.

## Consequences
- Adding a new status or transition means editing one dict, not hunting through
  services and views for every place that currently checks `event.status`.
- `apps.inventory` has real content from Day 6 rather than sitting empty until seat
  holds arrive, so the later concurrency work extends an existing module instead of
  carving one out of `apps.events`.
- `transition_event` reaching into `apps.inventory.tasks` (via a local import, to avoid
  a module-level import cycle with `apps.inventory.models` importing `apps.events.models`)
  is the one place `apps.events` depends on `apps.inventory`; nothing in the other
  direction depends on `apps.events.services`.
