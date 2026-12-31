# Deploying Ticketo

This covers two paths: a single VPS with `docker-compose.prod.yml`, and Render using
`render.yaml`. Both use the same production images (`backend/Dockerfile.prod`,
`frontend/Dockerfile.prod`), so moving between them later is mostly a matter of
re-pointing environment variables.

Neither path has been provisioned for this project — what follows was verified by
building and running the images locally (`docker build`, `docker run`, a manual hit on
`/api/health/ready/`), not by deploying them anywhere.

## Images

- `backend/Dockerfile.prod` — multi-stage build, runs as a non-root user, serves on
  `gunicorn` with `uvicorn.workers.UvicornWorker` (ASGI, so Channels websockets work),
  healthcheck on `/api/health/ready/`. The entrypoint runs migrations and
  `collectstatic` before starting the server.
- `frontend/Dockerfile.prod` — builds the Vite bundle with `VITE_API_URL` (and the
  Sentry vars) as build args, serves the static output from nginx with an SPA
  fallback.

## Required environment

See `backend/.env.prod.example` for the full list. At minimum:

- `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `FRONTEND_URL`
- `POSTGRES_*`, `REDIS_URL` / `CACHE_REDIS_URL` / `CHANNEL_REDIS_URL` /
  `WAITINGROOM_REDIS_URL`
- `PAYMENT_GATEWAY_BACKEND=stripe`, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` — or
  leave `PAYMENT_GATEWAY_BACKEND=fake` for a demo deployment with no real payments.
- `TICKET_SIGNING_PRIVATE_KEY` — generate one, don't reuse the dev default.
- `SENTRY_DSN` — optional; both frontend and backend run fine with it unset.

## Option A: a single VPS

```bash
cp backend/.env.prod.example .env.prod   # fill in real values
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
docker compose -f docker-compose.prod.yml exec backend python manage.py seed_demo
```

Put nginx or Caddy in front for TLS termination, pointing at ports 80 (frontend) and
8000 (backend). Point the Stripe webhook at `https://api.<your-domain>/api/payments/webhooks/stripe/`.

Postgres and Redis run as containers with named volumes in this setup — fine for a
single box, not a substitute for managed backups once there's real data to lose.

## Option B: Render

`render.yaml` is a blueprint: a managed Postgres instance, a Redis instance, the
backend web service plus a Celery worker and beat service (all three built from
`backend/Dockerfile.prod`), and the frontend as a static site. Render reads this file
automatically from a connected GitHub repo ("New +" → "Blueprint").

After the first deploy, set the secrets Render didn't generate for you (anything
marked `sync: false` in `render.yaml`: `DJANGO_ALLOWED_HOSTS`, `FRONTEND_URL`,
`STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `SENTRY_DSN`, and the frontend's
`VITE_API_URL`) from the Render dashboard, then redeploy.

## Fly.io

Not written out as a config file here, since it would just restate the same two
Dockerfiles against `fly.toml` — `fly launch` against `backend/Dockerfile.prod` and
`frontend/Dockerfile.prod` as two separate apps, with `fly secrets set` for the
environment variables above, covers it.

## After a deploy

- `curl https://api.<domain>/api/health/ready/` should return `{"status": "ok", ...}`.
- `python manage.py seed_demo` gives you one account per role
  (`demo-owner@example.com` / `demo-manager@example.com` / `demo-scanner@example.com` /
  `demo-buyer@example.com`, password `DemoPass123!`) and two events ready to buy from.
- Point the Stripe webhook endpoint at the deployed backend before switching
  `PAYMENT_GATEWAY_BACKEND` to `stripe` for real — without it, orders will sit in
  `awaiting_payment` forever.
