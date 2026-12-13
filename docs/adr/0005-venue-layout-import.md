# 0005 — Venue layout import is a full replace, not a diff/merge

## Status
Accepted

## Context
A venue's seat map (`Section -> Row -> Seat`, plus standing `GeneralAdmissionZone`s) is
imported as one JSON document rather than built field-by-field through CRUD endpoints,
since organizers typically design the map in an external tool and upload the result.
The question is what happens on a second import of the same venue: diff against the
existing layout and patch it, or replace it outright.

A diff-based import has to decide how to match incoming rows/seats to existing ones
when names or labels change, what happens to seats that disappear from the new file but
have already sold tickets, and how to report that mismatch back to the caller. None of
that is needed yet — at this stage a venue has no events or inventory tied to its seats.

## Decision
`import_venue_layout` deletes the venue's existing `Section`s and
`GeneralAdmissionZone`s and recreates them from the submitted document, inside one
`@transaction.atomic` block. `Seat` and `Row` cascade-delete with their `Section`, so
there's nothing left to clean up by hand.

Seats are the only high-cardinality part of the import, so they're the only part built
with `bulk_create`: `Section`/`Row` objects are created one at a time (their counts are
small and callers may rely on getting back real instances), while every `Seat` across
every row is collected into a single list and inserted in one `bulk_create` call. This
is what keeps a 5000-seat import under the day's performance budget.

## Consequences
- Re-importing a layout is always safe to retry and easy to reason about: the result
  only ever depends on the submitted document, never on what was there before.
- Once seats can be referenced by inventory/tickets (from Day 6 onward), a layout
  re-import that removes a seat with sold tickets needs its own guard — out of scope
  here, tracked as a follow-up for whichever day wires up inventory against seats.
- The validation serializers reject an empty `rows`/`seats` list and duplicate
  names/labels before the transaction starts, so a bad document never reaches the
  delete step.
