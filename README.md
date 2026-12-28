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

## Project layout

```
backend/   Django project, one app per domain under apps/
frontend/  React + TypeScript app (Vite)
infra/     deployment-related configuration
docs/      architecture decision records
```

## Architecture decisions

See [`docs/adr`](docs/adr) for the reasoning behind structural choices.
