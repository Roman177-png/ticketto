# 0001 — Modular monolith over microservices

## Status
Accepted

## Context
Ticketo has several bounded domains (accounts, events, inventory, orders, payments,
tickets, checkin, waitingroom, resale) with a lot of cross-domain coordination,
especially around checkout and seat inventory. A microservices split would add
network calls and distributed transactions exactly where strong consistency matters
most (seat holds, payments).

## Decision
Build a single Django project with one app per domain under `backend/apps/`. Apps
communicate through each other's `services`/`selectors`, never through direct model
imports for writes. Each app keeps its own `api/`, `services.py`, `selectors.py`,
`models.py`, `events.py`.

Within each app:
- `api/` is thin: validation and serialization only, no business rules.
- `services.py` holds all writes and enforces invariants, wrapped in
  `@transaction.atomic` where consistency requires it.
- `selectors.py` holds all reads, with querysets scoped and optimized.

Cross-app side effects (emails, WebSocket broadcasts, Celery tasks) are dispatched
via `transaction.on_commit`, never from inside an open transaction.

## Consequences
- Single deployable unit, single database, no distributed transactions.
- Domain boundaries are enforced by code review and import discipline, not by
  network isolation — a cross-app model import is a review finding, not a 500.
- If a domain later needs independent scaling (e.g. the waiting room under load),
  it can be extracted since the service-layer boundary already exists.
