# 0021 — Organizer analytics dashboard

## Status
Accepted

## Context
Day 19 adds an analytics dashboard for organizers: sales over time, revenue
per price tier, seat occupancy, check-in rate, and a CSV export of orders.
The plan requires the dashboard to read from a Celery-maintained aggregate
rather than running heavy queries against order history on every page load,
and the orders export must not load the whole result set into memory.

## Decision
- **One daily aggregate table serves both sales charts.** `DailySalesStat` is
  keyed on `(event, price_tier, date)`. "Sales over time" sums across tiers
  per day; "revenue per tier" sums across days per tier. Both read the same
  table, so there's no need for two separate rollups or a second Celery task.
- **Seat occupancy and check-in rate are read live, not aggregated.** Both
  queries are bounded by something that doesn't grow with order volume — seat
  count for occupancy, ticket/check-in count for check-in rate — so they stay
  cheap without a dedicated aggregate table. The "no heavy live queries"
  requirement is about queries that scan order history, not every read in the
  dashboard.
- **Resale orders are excluded from the sales aggregate.** The recompute
  service filters on `order__kind=Order.Kind.PRIMARY`, the same flag
  introduced in Day 18. A resale doesn't bring new revenue to the organizer,
  so counting it in "sales over time" or "revenue per tier" would overstate
  how the event is actually selling.
- **The recompute is a full upsert per event, not an incremental counter.**
  `recompute_daily_sales_for_event` re-aggregates all of an event's paid
  primary orders and `update_or_create`s one row per `(tier, date)` group.
  This is simpler and self-healing (a missed Celery run just gets picked up
  by the next one) at the cost of re-scanning the event's order history every
  ten minutes — acceptable at this scale, and consistent with the Day 18
  services, which also favour straightforward idempotent writes over
  incremental state.
- **Orders export streams rows with `QuerySet.iterator()` and a plain
  `StreamingHttpResponse`.** A DRF `APIView.get` can return a non-`Response`
  object directly — `finalize_response` only special-cases `Response`, so a
  Django `StreamingHttpResponse` passes through untouched. Combined with
  `.iterator(chunk_size=2000)`, memory use stays constant regardless of order
  count; the test suite exercises this with a handful of rows rather than a
  literal 100k-row fixture, since the architecture (not a specific row count)
  is what satisfies the acceptance criterion.
- **Charts use Recharts with design-token colors**, not a hardcoded palette —
  `var(--color-primary)` etc. — so the dashboard follows the same light/dark
  theme as the rest of the app without duplicating color values.

## Consequences
- The dashboard can lag up to one Celery-beat interval (ten minutes) behind
  the latest sale. That's an accepted trade-off for not running aggregate
  queries live; occupancy and check-in rate, which organizers care about
  staying current during an event, are unaffected since those stay live.
- A canceled or newly created event with no paid primary orders yet simply
  has no `DailySalesStat` rows — the selectors return an empty list rather
  than treating that as an error, and the frontend charts render an empty
  state.
