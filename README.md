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

## Project layout

```
backend/   Django project, one app per domain under apps/
frontend/  React + TypeScript app (Vite)
infra/     deployment-related configuration
docs/      architecture decision records
```

## Architecture decisions

See [`docs/adr`](docs/adr) for the reasoning behind structural choices.
