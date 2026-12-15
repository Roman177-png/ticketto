# 0008 — Frontend session state and token refresh

## Status
Accepted

## Context
The backend issues a short-lived JWT access token in the response body and a longer-lived
refresh token as an `HttpOnly` cookie scoped to `/api/auth/`. The frontend needs to: keep
the access token available to every API call, recover silently from an expired access
token without logging the user out, survive a full page reload (no access token exists
anywhere until it's fetched), and avoid piling up duplicate refresh calls when several
requests 401 at the same moment (e.g. a dashboard firing multiple queries in parallel).

## Decision
- The access token lives only in a zustand store (`useAuthStore`), in memory, never in
  `localStorage`/`sessionStorage`. The refresh token is never touched by JS at all — it's
  `HttpOnly`, sent automatically by the browser via `withCredentials: true`.
- On app boot, `useBootstrapAuth()` calls `/api/auth/refresh/` once; if the refresh
  cookie is valid it gets a fresh access token and follows up with `/api/auth/me/` to
  populate the user object, moving `status` from `idle` to `authenticated`; otherwise
  `status` becomes `anonymous`. `ProtectedRoute` renders a spinner while `idle` and only
  evaluates the guard once that settles, so a logged-in user refreshing the page doesn't
  get bounced to `/login` for a frame.
- A single axios instance (`src/lib/api-client.ts`) carries two interceptors: the request
  interceptor attaches `Authorization` from the store; the response interceptor catches a
  401, and if one is already in flight, queues the failed request's retry behind it
  (`pendingQueue`) instead of firing a second refresh call. The first 401 triggers the
  refresh; on success every queued request retries with the new token, on failure the
  queue rejects and the session is cleared. The refresh endpoint itself, and requests
  already retried once, are excluded from triggering another refresh, so a genuinely
  expired refresh token fails once and logs the user out rather than looping.
- This same instance is wired into the generated OpenAPI client as its mutator (ADR
  0007), so every generated hook gets the interceptor behavior for free.

## Consequences
- Losing the access token on every full reload (by design — it's never persisted) costs
  one extra round trip on load (`refresh` then `me`) in exchange for not exposing a
  usable token to `localStorage`/XSS.
- Role-based route guarding (organizer vs. scanner vs. attendee) is not implemented yet —
  `ProtectedRoute` only checks authentication, not role/membership. That needs real
  organization/membership data flowing through the store, which lands once the frontend
  starts consuming the organizations API.
