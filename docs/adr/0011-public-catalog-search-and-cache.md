# 0011 — Public catalog: Postgres search and domain-event cache invalidation

## Status
Accepted

## Context
Day 10 needs a public, unauthenticated event catalog with filtering (city, date,
category, price) and typo-tolerant full-text search, cached in Redis, with the cache
invalidated whenever something it serves changes. None of this fit cleanly into the
existing organizer-facing `apps.events` read/write surface, which is tenant-scoped and
authenticated.

## Decision
- **New `apps.catalog` app**, not more views bolted onto `apps.events`: it owns the
  public API (`GET /api/catalog/events/`, `GET /api/catalog/events/{id}/`), the Redis
  cache, and cache invalidation. It reads through `apps.events.selectors` — it never
  touches `apps.events`' models directly — so the "api -> services -> selectors ->
  models" rule still holds per app, and `apps.catalog` stays a thin read-only layer
  over another app's domain.
- **Search**: `Event` gets a stored `search_vector` (`SearchVectorField`, `GinIndex`)
  kept current by a Postgres trigger (`tsvector_update_trigger` on `name`/`description`,
  installed in the migration, not in application code) rather than recomputed per query
  or maintained from a service/signal. This is the standard Django+Postgres full-text
  pattern and the only way to guarantee the GIN index is actually used by the exact
  query DRF issues — a query-time `SearchVector(...)` expression would have to match
  verbatim to hit a matching functional index, which is fragile. For typo tolerance, a
  second GIN index (`gin_trgm_ops` on `name`, `pg_trgm` extension) backs a
  `name__trigram_similar` fallback OR'd into the same filter, so "consert" still finds
  "Concert Night".
- **Filters** (city, category, date range, price range) are plain selector arguments on
  `search_public_events`, validated by a `PublicEventFiltersSerializer` before the view
  calls the selector — same "validate at the edge, trust it after" shape as every other
  view in the codebase. Price range filters against `Min`/`Max` annotations over
  `price_tiers__price_amount`, since a listing shows a price band, not one number.
- **Cache invalidation is a generation counter, not key tracking.** A list query's cache
  key embeds a version number (`catalog:events:list:version` in Redis); invalidating
  bumps that counter instead of deleting every `(filters, page)` combination that might
  have cached the stale data — there's no practical way to enumerate those keys with the
  `redis` cache backend's `cache.delete()`. The detail cache is one key per event id and
  is deleted outright.
- **Domain events, for real this time**: `apps.events.events.EventCatalogChanged` is
  dispatched via a small synchronous in-process bus (`apps.common.events.register`/
  `dispatch`, a dict of handlers keyed by event type — no Celery, no persistence; this is
  same-process decoupling, not cross-service messaging) from `transition_event` and
  `create_price_tier`, both inside `transaction.on_commit` so a rolled-back write never
  invalidates a cache entry that was still accurate. `apps.catalog`'s `AppConfig.ready()`
  registers the handler that calls `invalidate_event_cache`. This is the first real use
  of the `events.py` file CLAUDE.md's per-app layering has set aside since day one.

## Consequences
- Any future write that changes what the public catalog shows (cancelling, renaming,
  re-pricing) needs to remember to dispatch `EventCatalogChanged`; nothing enforces this
  automatically. Acceptable for now — the alternative (deriving it from Django's
  `post_save` signals) would put business meaning back into signals, which CLAUDE.md
  rules out.
- The trigger-maintained `search_vector` means raw SQL (`bulk_update`, a future data
  migration) that bypasses `save()` will not refresh it — same caveat as any DB trigger,
  worth a comment at the next bulk-write call site if one appears near `Event`.
- The version-counter cache strategy only fully invalidates list caches; it cannot
  selectively invalidate "just the page that changed" (not needed here — list pages are
  cheap to recompute and short-lived, 5 minutes).
