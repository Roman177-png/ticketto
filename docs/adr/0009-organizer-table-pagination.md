# 0009 — Page-number pagination for organizer tables

## Status
Accepted

## Context
The organizer panel's events and members lists need sorting and filtering controlled by
the user and reflected in the URL (so a reload or a shared link keeps the same view).
`apps.common.pagination.DefaultCursorPagination` (ADR none, added Day 2) already existed
for feed-like endpoints, but cursor pagination ties the page cursor to a single fixed
ordering — changing the sort field invalidates the cursor, which is exactly the
interaction these tables need to support. It also has no concept of "page 3 of 7" for a
table with page-number controls.

## Decision
- Added `DefaultTablePagination(PageNumberPagination)` in `apps.common.pagination`
  alongside the existing cursor paginator, used only by views backing an organizer table
  (`EventListCreateView.get`, `MembershipListView.get`,
  `InvitationListCreateView.get`). `DefaultCursorPagination` stays as-is for any future
  feed-style endpoint.
- Sorting is a server-side `ordering` query parameter validated against an explicit
  per-selector whitelist (`apps.common.ordering.resolve_ordering`), not DRF's
  `OrderingFilter`, since these are plain `APIView`s without a `filter_backends` pipeline.
  An unknown field raises a 400 rather than silently falling back to the default order.
- Filtering (`status`, `search` on events; `role` on members) is handled the same way as
  sorting: validated in the view, applied in the selector, never passed through to the
  ORM unchecked.
- Because these list views return a paginated envelope (`{count, next, previous,
  results}`) instead of a bare array, drf-spectacular's "is this a list operation"
  heuristic — which keys off the response being `Serializer(many=True)` — no longer fires,
  and it named the operation `..._retrieve` instead of `..._list`, colliding with the
  single-item GET on the same resource. Fixed by setting `operation_id` explicitly on
  these three `@extend_schema` calls rather than relying on the heuristic.
- The frontend keeps `page`, `ordering`, `status`/`role` and `search` entirely in
  `useSearchParams`, with no local component state duplicating them — the URL is the
  single source of truth for a table's view, which is also what made the inferred
  `operation_id` collision easy to catch: orval silently generated only one of the two
  colliding hooks instead of erroring, so the missing `useOrganizationsEventsList` hook
  surfaced immediately once the frontend tried to import it.

## Consequences
- Any future paginated admin-style endpoint should follow the same three pieces:
  `DefaultTablePagination`, an explicit ordering whitelist, and an explicit
  `operation_id` on its `@extend_schema`.
- Page-number pagination means the result set can shift between two calls if rows are
  inserted or removed concurrently (unlike a cursor). Acceptable for an organizer's own
  dashboard; would need reconsidering for a high-churn, high-traffic listing.
