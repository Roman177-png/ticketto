# Load test: 500 buyers vs. 100 seats

## Goal

Prove the seat-hold concurrency guarantee (`select_for_update(skip_locked=True)`
in `hold_seats`, see [ADR 0012](adr/0012-seat-locking-strategy.md)) holds under
real concurrent load, not just under a multi-threaded unit test: 500 simulated
buyers each try, in a single wave, to hold one of only 100 seats on one event.
No seat should ever end up sold to more than one buyer.

## Setup

- Event with one venue section, 100 seats, one price tier, status `on_sale`.
- 500 buyer accounts, created directly (bulk password hash, bypassing the
  per-user PBKDF2 + password-validator cost of going through the normal
  registration flow — this is fixture setup, not something under test).
- [Locust](https://locust.io) 2.49, run from the host against the dev stack
  (`docker compose up`) at `http://localhost:8000`.
- All fixture and run commands:

  ```
  docker compose exec backend python manage.py seed_load_test --reset
  docker compose exec backend python manage.py seed_load_test > locust/seed.json
  cd locust && python -m venv .venv && ./.venv/Scripts/pip install -r requirements.txt
  ./.venv/Scripts/python -m locust -f locustfile.py --host http://localhost:8000 \
      --users 500 --spawn-rate 50 --run-time 90s --headless \
      --csv ../docs/load-test --html ../docs/load-test-report.html
  ```

- Each simulated user authenticates with a JWT minted directly by the seed
  command rather than through `POST /api/auth/login/`. That endpoint is
  throttled to 10/min per IP against credential stuffing — a real and desired
  limit, but not one this test is exercising, since all 500 simulated users
  share the runner's one IP. Hitting it from here would cap the whole run at a
  few logins a minute and never actually load the seat-hold endpoint.
- Each user makes exactly one attempt (hold → create order → checkout), then
  stops — this models "500 buyers attack 100 seats" as one wave, not 500
  buyers retrying forever.

## Result: zero double sales

After the run, every seat was checked directly against the database:

| Check | Result |
|---|---|
| Seats held/sold | 99 / 100 (one seat never got picked in 500 random draws over 100 seats — expected) |
| Seats with more than one active hold | **0** |
| Order items referencing the same seat more than once | **0** |
| Users holding more than one seat | **0** |

```
seat statuses: [{'status': 'available', 'c': 1}, {'status': 'held', 'c': 99}]
users with >1 active hold: []
seats appearing in >1 order item (double-sell): []
```

`hold_seats`'s `select_for_update(skip_locked=True)` did exactly what it's
supposed to: of 500 concurrent attempts, 99 won a seat (`201`), 401 lost the
race on an already-held seat and got back `409 Conflict`
(`SeatUnavailableError`) instead of a second ticket for the same seat.

## Request stats

| Endpoint | Requests | Failures | Median | p95 | Max |
|---|---|---|---|---|---|
| `POST /seat-holds/` | 500 | 401 (expected `409`s) | 41.0s | 53.0s | 53.6s |
| `POST /orders/` | 99 | 0 | 11.0s | 14.0s | 14.0s |
| `POST /orders/{id}/checkout/` | 99 | 0 | 13.0s | 14.0s | 14.6s |

Full stats, failures and the interactive charts (response time distribution,
RPS over time) are in [load-test-report.html](load-test-report.html) and the
raw `load-test_*.csv` files next to this document.

## Two things the run found

1. **Postgres' default `max_connections` (100) is not enough for a burst this
   size.** Django opens one connection per request with no pooler in front;
   500 near-simultaneous requests briefly need more than 100 at once. The dev
   `docker-compose.yml` now starts Postgres with `max_connections=300` to let
   this test (and any future one) run — see the comment next to that setting.
   A real deployment would put PgBouncer (or a managed equivalent) in front of
   Postgres rather than keep raising this number; that's out of scope here and
   left for the production-deploy day.
2. **Response times under this burst are high (tens of seconds at the
   median).** The backend runs as a single `uvicorn` process in this
   docker-compose setup — Day 21's production Docker image adds `gunicorn`
   with multiple `uvicorn` workers, which this number should improve
   substantially. The point of this test was correctness under contention, not
   throughput, so no further tuning was done here; it's worth re-running this
   same scenario once Day 21 lands to see the difference.

## Reproducing

`locust/locustfile.py` and `locust/seed.json` (regenerate with
`manage.py seed_load_test`, the committed one is just the shape) are enough to
replay this. `manage.py seed_load_test --reset` puts the fixture event back to
100 available seats before a rerun.
