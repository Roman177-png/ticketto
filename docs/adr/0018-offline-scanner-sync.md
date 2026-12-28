# 0018 — Offline-first scanner with first-scan-wins sync

## Status
Accepted

## Context
Day 16 builds the gate scanner: a PWA that has to keep working with no network at
all (venues are often a connectivity dead zone), while still catching a ticket
that gets scanned twice — at the same gate, or at two different gates that can't
see each other until they're both back online.

## Decision
- **The scanner verifies signatures itself, offline, with the same Ed25519 scheme
  Day 15 built** — it downloads the event's public key and a manifest of every
  ticket's `{id, version, status}` once (`GET .../checkin/manifest/`), then decodes
  and checks each QR code's signature in the browser with `tweetnacl`, against that
  cached manifest. A scan is red (revoked, stale version, wrong event, unknown
  ticket, bad signature) entirely from local state — no round trip needed to tell
  a forged or expired ticket from a good one.
- **"Already scanned" is not decided offline with full confidence — only a sync
  with the server is authoritative.** The client optimistically flags a local
  repeat (same ticket queued earlier on this device) as a likely duplicate, but the
  server's `sync_scan_batch` (`apps.checkin.services`) is the one place that knows
  about every gate at once. Each scan the client sends identifies itself by
  `client_scan_id` (a UUID the device generates), so a retried sync after a network
  blip can't double-count it.
- **First scan wins, judged by `scanned_at` (the device's clock), not by sync
  order.** `sync_scan_batch` sorts an incoming batch by `scanned_at` before
  processing, and when a newly-synced scan turns out to have happened *before* an
  already-accepted one for the same ticket, it demotes the earlier-accepted row to
  `duplicate` and accepts the new one instead. A gate that was offline for an hour
  and syncs late doesn't lose to a gate that happened to have signal — whichever
  phone's clock says it scanned the ticket first keeps the accept. This is a
  deliberate tradeoff: it trusts client clocks, which is weaker than a server
  timestamp, but a server timestamp would always favor whichever gate reconnects
  first, which is worse for this specific failure mode.
- **Concurrency is handled the same way Day 11's seat holds and Day 13's discount
  codes are** — `select_for_update()` on the `Ticket` row (and again on the
  existing accepted `CheckIn`, if any) inside one transaction per scan, so two
  gates syncing the same ticket at the same instant still only produce one
  accepted row; covered by a threaded test
  (`test_concurrent_scans_of_the_same_ticket_at_two_gates_accept_exactly_one`).
- **The PWA's service worker is scoped to `/scanner` and registered manually**
  from `ScannerLayout`, not injected globally by `vite-plugin-pwa`'s usual
  `virtual:pwa-register` auto-injection into `index.html`. The buyer-facing site
  must never have a service worker that could serve stale catalog or event data;
  only the scanner — which genuinely needs to work with no network — opts in.
- **IndexedDB (via `idb`), not `localStorage`,** holds the manifest and the scan
  queue — both can grow past what's comfortable in synchronous, string-only
  `localStorage`, and the queue needs structured records (per-scan sync state).

## Consequences
- A scan accepted offline can be silently downgraded to `duplicate` once the
  device syncs, if another gate's earlier scan turns up. The current UI doesn't
  surface that reversal after the fact (the gate already let someone through) —
  worth a follow-up (e.g. a visible "recent scans" list showing the authoritative
  result once synced) rather than something this day builds.
- First-scan-wins by client clock assumes gates' clocks are roughly correct. A
  device with a badly wrong clock could win a conflict it shouldn't. Out of scope
  for a portfolio build; a real deployment would want the device to sync its clock
  via NTP or at least flag a large clock skew against the server's own time.
- While building this day's offline verification code, `tsconfig.app.json` turned
  out to never have had `"strict": true` set — without `strictNullChecks`,
  TypeScript doesn't reliably narrow a discriminated union through `if (!x.ok)` or
  a post-`if` fallthrough, which produced a real (if harmless, in this case) type
  hole. Turning `strict` on surfaced zero new errors anywhere else in the existing
  codebase, so it's enabled now rather than worked around.
