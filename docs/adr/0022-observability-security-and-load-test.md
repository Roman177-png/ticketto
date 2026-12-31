# 0022 — Observability, security hardening, and the first load test

## Status
Accepted

## Context
Day 20 covers four largely independent pieces: error tracking and metrics, an
audit trail of organizer actions, a round of security hardening (headers, CSP,
rate limits on purchase endpoints), and a Locust load test proving the seat
inventory stays consistent under real concurrent load.

## Decision
- **The audit log is recorded at the view layer, not inside each service.**
  `apps.audit.services.record_action` is called right after a service call
  succeeds, from the views for event transitions, discount code creation, and
  organization member invite/role-change/removal/invitation-revoke — the
  handful of mutations an organizer would reasonably want a paper trail for.
  Threading an `actor` parameter through every one of those services (several
  of which are also called from contexts with no "actor" at all, like Celery
  tasks) would have meant widening unrelated signatures across four apps for a
  cross-cutting concern that only needs the request's user and the already
  fully-formed result. The write isn't wrapped in the mutation's own
  transaction — if logging fails, the action that already committed still
  stands, which is the safer failure mode for an audit trail than making a
  successful organizer action depend on it.
- **Prometheus metrics are a mix of counters and gauges, chosen per what's
  actually cheap to track at the point it changes**, not computed separately
  on scrape: `ticketo_seat_holds_active` (a gauge, inc'd in `hold_seats`,
  dec'd everywhere a hold is released or expires — including the lazy
  expiry inside `hold_seats` itself), `ticketo_tickets_issued_total` (a
  counter, incremented where `issue_tickets_for_order` already knows exactly
  how many rows it just created), and `ticketo_waiting_room_queue_length`
  (a gauge per event, set every time `admit_next_batch`'s Celery-beat tick
  already computes `zcard` on that event's queue — no extra query). All three
  update inside `transaction.on_commit`, so a rolled-back mutation doesn't
  skew a counter that's supposed to reflect committed state.
- **`django-prometheus` wraps the Postgres backend and middleware, not the
  cache or Celery** — DB query counts and request latency are the metrics
  worth having out of the box; wiring Celery task metrics or cache metrics
  wasn't needed for anything this day's custom metrics or the load test
  report actually look at.
- **Sentry only initializes when `SENTRY_DSN` is set.** Demo mode and CI run
  with no key at all; `sentry_sdk` silently no-ops every call when `init()`
  was never called, so nothing downstream needs to branch on whether it ran.
  Same pattern on the frontend (`initSentry()` is a no-op without
  `VITE_SENTRY_DSN`).
- **CSP is a small hand-written middleware, not a new dependency.** The
  policy is strict (`default-src 'self'`, no inline scripts beyond what the
  app itself serves) with one exemption: `/api/docs/`, since Swagger UI's
  default asset bundle loads from a CDN and there was no reason to add the
  `drf-spectacular-sidecar` dependency just to self-host it for an internal
  docs page.
- **New rate limits target the purchase path specifically**: seat-hold
  creation, order creation, order checkout, and resale purchase each get
  their own `ScopedRateThrottle` scope (20–30/min), distinct from the
  existing `auth-*` scopes. These are generous enough not to interfere with
  a real buyer moving through checkout, but they cap how fast one account can
  hammer the inventory-locking code path — the thing a would-be scalper bot
  would actually want to do.
- **The load test mints JWTs directly instead of calling `/api/auth/login/`.**
  That endpoint's existing `auth-login` throttle (10/min per IP) is correct
  and desired — it's just not what "500 buyers attack 100 seats" is testing,
  and with every simulated buyer sharing the test runner's one IP, routing
  all 500 through it would throttle the login step, not the seat-hold step.
  `manage.py seed_load_test` mints each buyer's access token with
  `AccessToken.for_user`, the same token `django-rest-framework-simplejwt`
  would have issued through login.
- **Postgres' dev `max_connections` is raised to 300** (from the default
  100) in `docker-compose.yml`, discovered because the first full-scale run
  of the load test failed with "sorry, too many clients already" — expected,
  since Django opens one connection per request with nothing pooling them in
  front. Documented as a dev-only workaround in `docs/load-test.md`: the
  production-shaped answer is a connection pooler (PgBouncer or equivalent)
  in front of Postgres, not an ever-higher connection ceiling.

## Consequences
- The audit log only covers the mutations explicitly instrumented above —
  it's not a generic "every write anywhere" trail. Extending it to another
  action means adding one `record_action` call at that view, the same way.
- Prometheus metrics run single-process (this project still runs a single
  `uvicorn` process per Day 20; see `docs/load-test.md`). Moving to multiple
  `gunicorn` workers in Day 21 will need `prometheus_client`'s multiprocess
  mode (a shared `PROMETHEUS_MULTIPROCESS_DIR`) for `/metrics` to report
  correctly across workers — not needed yet, but worth remembering then.
- The load test proved the correctness property (zero double sales) but also
  surfaced that a single ASGI process gets very slow under a 500-request
  burst (tens of seconds at the median) — expected, and explicitly left for
  Day 21's multi-worker production image rather than chased here.
