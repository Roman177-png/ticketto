# 0010 — Seat map editor: two surfaces, snapshot undo, SVG canvas

## Status
Accepted

## Context
The plan's "edytor mapy miejsc" bundles two things that turned out not to share a data
model: drawing a venue's physical layout (sections, rows, seats, GA zones) and assigning
price tiers to specific seats/zones for one event. The Day 5 layout import/export
endpoints (`GET`/`POST /venues/{id}/layout/`) are a full-replace JSON contract with no
stable seat IDs — reasonable for round-tripping a floor plan, useless for Day 6's
`PriceAssignment`, which points at a real `Seat`/`GeneralAdmissionZone` row. There was no
endpoint exposing those IDs to the frontend at all.

## Decision
- Two separate routes share one canvas component instead of one combined editor:
  - `/organizer/:organizationId/venues/:venueId/layout` edits geometry only and saves
    through the existing Day 5 import endpoint. Seats here carry client-generated
    (`crypto.randomUUID()`) local IDs, since the import contract has no server IDs to
    round-trip.
  - `/organizer/:organizationId/events/:eventId/seat-map` assigns price tiers. It needed
    real backend IDs, so this day adds three read-only endpoints: `GET
    /venues/{id}/seats/`, `GET /venues/{id}/zones/`, and `GET
    /events/{id}/price-assignments/` (the last so the map can colour seats by their
    current tier). All three are thin selector-backed views, no new write paths — writing
    still goes through the Day 6 `price-tiers/{id}/seats/` and `/zones/` endpoints.
  - `GeneralAdmissionZone` has no coordinates in the data model, so it is never drawn on
    the canvas in either surface — only listed in a sidebar panel.
- Undo/redo uses whole-layout snapshots (`past`/`present`/`future` stacks, capped at 100)
  rather than inverse commands. The plan's wording ("wzorzec command") suggests per-action
  inverses, but a snapshot is simpler and correct by construction for a layout small
  enough to clone cheaply (even at 2000+ seats, cloning the array on a discrete action
  like "generate rows" or "move seats" is not the hot path — rendering is). Revisit if
  layouts grow far past this scale or memory becomes an issue.
- "Zaznaczanie wielu miejsc lassem" is implemented as an axis-aligned marquee rectangle,
  not a freeform lasso. A rectangle covers the actual use case (select a block of seats)
  with far less code and no point-in-polygon test; a true lasso can be added later if
  irregular selections turn out to matter.
- The canvas is plain SVG behind a single pan/zoom `<g transform>`, not react-konva —
  avoids a new rendering dependency for what is, at this scale, a few hundred DOM nodes.
  Performance at 2000+ seats (the day's acceptance bar) comes from two things: viewport
  culling (only seats inside the current visible world-rect ± a margin are rendered, from
  the transform plus a `ResizeObserver`-tracked container size) and `React.memo` on each
  seat node with a comparator over just `x`/`y`/`label`/`fill`/`selected`.
- Dragging seats does not dispatch on every `pointermove`. The first version did, which
  would have pushed one undo snapshot per mouse-move event in a single drag. Drag state
  now buffers an absolute offset from the drag's start position and renders it as a
  visual-only adjustment; the real `move_seats` dispatch fires once, on `pointerup`.

## Consequences
- The venue editor and the price-tier assignment page will drift in small ways (one
  allows dragging, the other is selection-only) but both stay on `SeatCanvas`, so a future
  change to pan/zoom/culling benefits both without duplication.
- Local IDs in the venue editor mean a reload always starts from whatever the server last
  stored, with no way to recover an uncommitted edit — acceptable since there is an
  explicit "Save layout" action and no autosave.
- The new read endpoints are venue/event-scoped the same way as every other view in these
  apps (`get_organization_for_user` + `get_venue_for_organization`/`get_event_for_organization`),
  so tenant isolation holds without special-casing.
