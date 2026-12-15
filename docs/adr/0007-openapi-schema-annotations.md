# 0007 — Explicit OpenAPI annotations on every view, generated client checked in

## Status
Accepted

## Context
The frontend is required to get its API types from a generated OpenAPI client, never
from hand-written interfaces, so the two can't silently drift. Every backend endpoint so
far is a plain `APIView` (per ADR 0002's thin-view convention) that builds its own
serializer instance inside `get`/`post` rather than declaring a DRF `serializer_class`.
`drf-spectacular` can only infer a request/response schema by introspecting that kind of
class attribute (as `generics` views expose it); a bare `APIView` gives it nothing to
look at. Generating the client against the real schema (`curl .../api/schema/?format=json`
then `orval`) surfaced this immediately: every single operation came back typed as
`apiClient<void>`, with no request body type at all — technically "generated", but
useless for forms or type safety.

## Decision
- Every view method that previously lacked a schema gets an explicit
  `@extend_schema(request=..., responses={...})` from `drf_spectacular.utils`, pointing
  at the same serializer the method already uses internally. No new serializers were
  invented purely for documentation; a couple of small ones were added where none
  existed for the response shape (`AccessTokenSerializer`, `LoginSerializer` for the two
  JWT endpoints that built their request/response by hand instead of through a
  serializer class).
- The OpenAPI document is fetched from the running backend and committed at
  `frontend/openapi.json`; `orval.config.ts` reads from that file, not a live server, so
  the client regenerates the same way in CI as on a laptop. `npm run api-client` (wired
  to `make api-client`) re-fetches the schema and reruns `orval`.
- The generated client (`frontend/src/api/generated/`) is committed, excluded from
  ESLint/Prettier (it's not hand-maintained code), and consumed by feature hooks — e.g.
  `apps/accounts`' endpoints become `useAuthLoginCreate`/`useAuthMeRetrieve`/etc. with
  real `Login`/`User`/`AccessToken` types instead of `void`.
- Axios is the generated client's HTTP layer via a custom mutator
  (`frontend/src/lib/api-client.ts`), not `fetch`, so the same instance also carries the
  refresh-token interceptor (ADR 0008).

## Consequences
- Every new endpoint going forward needs its own `@extend_schema` the moment it's
  written, or its generated client function comes back untyped again — this is now the
  checklist item, not a "nice to have".
- `organizations`, `venues` and `events` all mount under `/api/organizations/...`, so
  drf-spectacular's path-based tag inference puts every one of their operations under a
  single `organizations` tag/file. That's a cosmetic issue (not a typing one) deferred to
  whichever day first consumes those endpoints from the frontend — fix then is to tag
  each view explicitly via `@extend_schema(tags=[...])`.
- The committed `openapi.json` can drift from the live schema if a view changes and
  nobody reruns `make api-client`; nothing enforces regeneration automatically yet, so
  this relies on discipline until a CI check is added.
