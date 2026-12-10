# 0003 — RFC 7807 for API error responses

## Status
Accepted

## Context
DRF's default error shape differs by exception type: `{"detail": "..."}` for most
exceptions, a flat dict of field errors for validation, nothing standardized for
domain-specific failures (seat already held, discount code exhausted, etc.).
Frontend code ends up branching on shape instead of on `status`/`code`.

## Decision
All API errors are serialized as `application/problem+json`
(RFC 7807): `type`, `title`, `status`, `detail`, `instance`, plus a machine-readable
`code` and, for validation failures, an `errors` object with per-field messages.

This is implemented once, in `apps.common.api.exception_handlers.custom_exception_handler`,
wired up via `REST_FRAMEWORK["EXCEPTION_HANDLER"]`:
- `apps.common.exceptions.DomainError` subclasses (raised from services) map directly
  to their declared `status_code`/`title`/`code`.
- DRF's `ValidationError` is special-cased to surface field errors under `errors`.
- Everything else goes through DRF's default handler first (so `Http404`,
  `PermissionDenied`, throttling, etc. still get a response) and is then reshaped
  into the same envelope.

The handler mutates `request.accepted_renderer` because DRF's content negotiation
runs in `initial()`, before any exception can occur — by the time our handler runs,
`finalize_response` would otherwise overwrite it back to the default `application/json`.

## Consequences
- Every error response has the same predictable shape and content type, regardless
  of where it was raised.
- Services only need to raise a domain exception; they never construct a response.
- A genuinely unhandled `Exception` still produces Django's own 500 behavior — this
  ADR only covers errors DRF already knows how to classify.
