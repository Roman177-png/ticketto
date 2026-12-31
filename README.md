# Ticketo

Ticketing platform with reserved seating: seat holds with row-level locking,
Stripe payments, signed QR tickets, an offline-capable scanner, and a virtual
waiting room for high-demand sales.

Stack: Django + DRF + PostgreSQL + Redis + Celery + Channels on the backend,
React + TypeScript + Vite on the frontend.

## Requirements

- Docker and Docker Compose
- `make`

## Getting started

```bash
cp backend/.env.example backend/.env
make up
make migrate
```

- Backend: http://localhost:8000/api/health/
- Frontend: http://localhost:5173

## Development

```bash
make lint       # ruff + eslint
make typecheck  # mypy + tsc
make test       # pytest + frontend build
make fmt         # ruff format + prettier
```

### End-to-end tests

```bash
make up
docker compose exec backend python manage.py seed_demo
cd frontend
npx playwright install --with-deps chromium
npm run e2e
```

Covers a full purchase (fake payment gateway, same webhook path Stripe uses in
production), a ticket scan, and the organizer panel. Runs in CI against the
same `docker compose` stack.

## Scanner offline scenario

The scanner (`/scanner`) is a PWA scoped to work with no network at the gate:

1. Online once, pick an organization and event. This downloads the event's
   public key and a manifest of every ticket's id/version/status, cached in
   IndexedDB, and registers a service worker scoped to `/scanner` that caches the
   app shell so it still loads with no connection.
2. From then on, every scanned QR code is decoded and signature-checked in the
   browser (`tweetnacl`) against the cached manifest — revoked, reissued, wrong-
   event and forged codes are all caught locally, with no request made.
3. Each scan is queued in IndexedDB with a client-generated id. The device
   retries draining the queue on an interval and whenever the browser reports it's
   back online; nothing is lost by staying offline for the whole event.
4. On sync, the server is the authority on duplicates: the earliest `scanned_at`
   across every gate wins, even if that gate's device only reconnects later. See
   [ADR 0018](docs/adr/0018-offline-scanner-sync.md) for why.

## Virtual waiting room

An organizer can turn on a waiting room for a high-demand on-sale, from the
event page in the organizer dashboard. While it's on:

1. Visiting the seat map for that event redirects buyers to `/events/:id/waiting-room`
   instead, which joins them a spot in a Redis-backed FIFO queue.
2. A Celery beat task admits people from the front of the queue every 5
   seconds, at the organizer's configured rate, and hands each admitted buyer a
   short-lived access token.
3. Position and estimated wait update live over WebSocket; once admitted, the
   buyer is moved to the seat map automatically.
4. The seat-hold endpoint rejects a hold request without a valid token for any
   event with the waiting room on (`403`) — see
   [ADR 0019](docs/adr/0019-virtual-waiting-room.md).

## Transfers, resale, and cancellation refunds

- A buyer can transfer a valid ticket to another Ticketo account by email
  from `/tickets`; the old QR code stops working the moment the transfer
  completes.
- A buyer can list a valid ticket for resale at or below what they paid for
  it; anyone can buy it from the event's public page, through the same
  checkout/payment flow as a first-sale ticket.
- Cancelling an event refunds every paid order for it automatically, revokes
  their tickets, and shows a refund count on the organizer's event page — see
  [ADR 0020](docs/adr/0020-transfers-resale-and-cancellation-refunds.md).

## Organizer analytics

- Every event's page links to an analytics dashboard: sales over time,
  revenue per price tier, a seat-occupancy heatmap, check-in rate, and a CSV
  export of orders.
- Sales and revenue charts read from a daily aggregate table that a
  Celery-beat task recomputes every ten minutes; occupancy and check-in rate
  are read live since both are cheap, bounded queries — see
  [ADR 0021](docs/adr/0021-organizer-analytics.md).

## Observability, security, and load testing

- Sentry (backend and frontend) and Prometheus metrics (`/metrics`), both
  optional and off by default — set `SENTRY_DSN` / `VITE_SENTRY_DSN` to turn
  on error tracking; demo mode and CI run with neither.
- An audit log of organizer actions (event transitions, discount codes, team
  membership changes) is visible under "Audit log" in the organizer sidebar.
- Security headers (CSP, `X-Frame-Options`, `Referrer-Policy`) and dedicated
  rate limits on seat-hold creation, order creation/checkout, and resale
  purchase.
- A Locust load test (`locust/`) simulates 500 buyers racing for 100 seats on
  one event, proving no seat is ever sold twice — see
  [docs/load-test.md](docs/load-test.md) and
  [ADR 0022](docs/adr/0022-observability-security-and-load-test.md).

## Production build and deploy

`backend/Dockerfile.prod` and `frontend/Dockerfile.prod` build production images
(gunicorn + uvicorn workers behind an ASGI app, nginx for the frontend static
build). `docker-compose.prod.yml` runs the whole stack on a single host;
`render.yaml` is a Render blueprint for the same images. See
[docs/deploy.md](docs/deploy.md) for the full walkthrough and
[ADR 0023](docs/adr/0023-e2e-tests-and-production-build.md) for the reasoning.

Demo accounts, seeded with `manage.py seed_demo` (password `DemoPass123!` for
all of them):

| Role     | Email                      |
| -------- | -------------------------- |
| Owner    | demo-owner@example.com     |
| Manager  | demo-manager@example.com   |
| Scanner  | demo-scanner@example.com   |
| Buyer    | demo-buyer@example.com     |

## Project layout

```
backend/   Django project, one app per domain under apps/
frontend/  React + TypeScript app (Vite)
infra/     deployment-related configuration
docs/      architecture decision records
```

## Architecture decisions

See [`docs/adr`](docs/adr) for the reasoning behind structural choices.
