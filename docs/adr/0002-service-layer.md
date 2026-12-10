# 0002 — Service/selector layer per app

## Status
Accepted

## Context
Without a convention, business logic tends to leak into views, serializers or model
`save()` overrides, which makes it hard to reuse, test or reason about transactions
and side effects — especially once seat holds, payments and refunds all touch the
same models from different entry points (API, Celery tasks, admin actions).

## Decision
Every app splits into:
- `api/` — views and serializers. Validate input, call exactly one service or
  selector, serialize the result. No conditionals that encode business rules.
- `services.py` — all writes. Keyword-only arguments, full type hints,
  `@transaction.atomic` when an operation must be all-or-nothing. Services raise
  domain exceptions (`apps.common.exceptions`) rather than returning error codes.
- `selectors.py` — all reads. Returns querysets or model instances, scoped and
  optimized (`select_related`/`prefetch_related`/`only`) at the selector, not at
  the call site.
- `models.py` — fields, DB constraints, and only the methods that belong to a
  single model instance (no cross-model orchestration).

A service may call another app's service or selector; it never imports another
app's models directly for writes. This is enforced by review, illustrated by
`apps/accounts/services.py` and `apps/accounts/selectors.py` (`register_user`,
`get_user_by_email`, `list_active_users`), which later days follow as the template.

## Consequences
- Views stay thin and are easy to test with request/response fixtures; services and
  selectors are tested directly without going through HTTP.
- Transactions and post-commit side effects have one obvious home (the service),
  instead of being scattered across signals and view code.
- Slightly more files per app for even small features, which is an acceptable
  trade-off once seat inventory and payment logic grow.
