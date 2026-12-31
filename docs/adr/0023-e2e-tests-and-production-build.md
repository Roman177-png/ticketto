## 0023 — E2E tests, checkout UI, and a production build

### Status
Accepted

### Context
Day 21 asks for Playwright E2E coverage of a purchase, a ticket scan, and the organizer
panel, a `seed_demo` fixture, a production Docker setup (gunicorn + uvicorn, nginx for
the frontend, health checks), and a deploy story. Writing the purchase E2E test
surfaced that no day had actually built the browser side of checkout: the seat map page
could hold seats, but nothing created an order, called checkout, or started a payment.
That had to be built first for the E2E test to test anything real.

### Decisions

**Checkout UI.** Added a "Proceed to payment" step to the seat map page: create the
order from the hold, call `checkout_order`, then `orders/{id}/payment-session/`, and
hard-navigate to the returned `checkout_url` (`window.location.href`, not a SPA route —
matches what a real Stripe Checkout redirect requires). Added `/orders/:id/success` and
`/orders/:id/cancel` routes. The success page polls the order until it reaches a
terminal status, because payment confirmation always arrives through the webhook, not
through the redirect itself — true for Stripe in production and for the fake gateway
used here.

**E2E auth against the fake gateway.** The fake payment gateway (used whenever Stripe
keys aren't set, including this whole demo stack) redirects straight back to the
frontend instead of a hosted checkout page, so there's no "pay" step to click through.
The test instead does what Stripe's webhook would do server-to-server: it reads the
`session_id` off the redirect URL and POSTs the `checkout.session.completed` event to
`/api/payments/webhooks/stripe/` directly. This is the same code path Stripe's real
webhook hits in production — nothing in the application is aware the request came from
a test.

**Ticket scan tested through the sync API, not the camera.** `CheckInSyncView` accepts
raw QR payload strings and does the signature/ownership verification itself; the
camera is a thin `html5-qrcode` wrapper around it, already covered by
`features/scanner/lib/verify.test.ts`. Driving an actual camera feed through a headless
browser for one more layer of coverage wasn't worth the flakiness, so the E2E test logs
in as the demo scanner and POSTs the purchased ticket's `qr_payload` to the sync
endpoint directly, asserting the scan is `accepted`.

**`seed_demo` is a separate command from `seed_load_test`.** The load-test fixture
optimizes for 500 near-identical buyer accounts and skips anything not needed for that
(no manager/scanner roles, no general admission event). The demo fixture needs one
account per role, a seated event and a general-admission event, both on sale — different
enough data shapes that sharing one command would mean threading a pile of flags through
both use cases instead of two short, readable ones.

**Production image: multi-stage, not slimmed further.** `backend/Dockerfile.prod` builds
in a stage with build tools (needed for any C extension that doesn't ship a wheel),
then copies only the synced venv and app code into a slim runtime stage running as a
non-root user, with `gunicorn -k uvicorn.workers.UvicornWorker` (ASGI, so Channels
websockets keep working) and a healthcheck against the existing `/api/health/ready/`
endpoint. `whitenoise` serves collected static files (Django admin, DRF's browsable
API) directly from the app container — no separate static file server, since the
volume of static assets here doesn't justify one. `frontend/Dockerfile.prod` builds the
Vite bundle with `VITE_API_URL` etc. as build args (baked at build time, same as dev)
and serves it from nginx with SPA fallback.

**Deploy docs cover configuration, not a live deployment.** No hosting account exists
for this project yet, and provisioning one isn't something this repo's automation
should decide on its own. `docker-compose.prod.yml`, `render.yaml`, and
`docs/deploy.md` give a working path to a real deployment (and were each exercised
locally — the prod images were built and booted, `/api/health/ready/` answers after
migrate, `whitenoise` serves `/static/`), but no environment was actually provisioned.

### Consequences
- The checkout UI is intentionally minimal (one button, no saved payment methods, no
  retry-on-expired-hold flow) — it exists to make the purchase path real and testable,
  not to be the final checkout experience.
- `docs/deploy.md` and `render.yaml` describe Render concretely and Fly.io/a VPS by
  reference to the same Docker images; only Render's blueprint got written out in full.
- Prometheus metrics (added Day 20) still run in-process per worker. Multiple gunicorn
  workers means `/metrics` only reflects whichever worker answers a given scrape;
  `prometheus_client`'s multiprocess mode is the real fix and is deferred until this is
  actually deployed with more than one worker.
