# 0004 — Multi-tenant scoping through selectors, not middleware

## Status
Accepted

## Context
From Day 4 onward, almost every resource in the system belongs to an `Organization`
(venues, events, orders, ...). Two failure modes have to be ruled out structurally,
not just by convention: an organizer seeing another organizer's data, and a scanner
being able to invite members or change roles.

A common approach is a middleware or manager that auto-scopes every query to a
"current organization" pulled from the request (subdomain, header, or session). That
works for a single active organization per request but breaks down once a user
belongs to several organizations with different roles in each, and it hides the
scoping inside implicit global state instead of an explicit function argument.

## Decision
- Every selector that returns organization-scoped data takes the acting `user`
  (or an already-resolved `organization` obtained *for* that user) as a required
  keyword argument — there is no `Organization.objects.all()` or
  `Membership.objects.filter(organization=organization)` without that user having
  already been checked for membership first. `get_organization_for_user` is the only
  way views obtain an `Organization`; it joins through `Membership` and raises
  `NotFoundError` (→ 404) if the user isn't a member, so a non-member can't
  distinguish "doesn't exist" from "not yours" by response shape.
- Role checks are a separate, later step from existence checks: a view first resolves
  the organization for the user (404 if not a member at all), then — only for actions
  that need it, like inviting — checks `Membership.role` and raises
  `PermissionDeniedError` (→ 403) if the role is insufficient. Membership roles are
  `owner`, `manager`, `scanner`; only `owner`/`manager` can invite.
- Invitations carry their own `role` and a random token with a 7-day expiry, checked
  in `accept_invitation`; accepting also verifies the invited email matches the
  accepting user, and that they aren't already a member.

## Consequences
- No per-request "current tenant" global state to get out of sync; every call site
  states which user it's scoping for.
- A developer adding a new organization-scoped model follows the same shape
  (`get_x_for_organization(*, organization, ...)`) instead of reinventing scoping.
- Slightly more verbose call sites (passing `user=` or `organization=` everywhere)
  in exchange for isolation bugs being visible in the selector's signature, not buried
  in a middleware nobody reads.
