# 0017 — Signed QR tickets and async issuance

## Status
Accepted

## Context
Day 15 turns a paid order into tickets a scanner can trust without a database
round trip for the hot path, and gets those tickets to the buyer as a PDF both in
the browser and by email. Three sub-problems: how the QR code proves a ticket is
genuine without being forgeable from the printed code alone, how a ticket reaches
the buyer without blocking the webhook response that creates it, and how PDF
generation and email get added without inventing a one-off hack on top of the
existing ports.

## Decision
- **The QR payload is signed, not just an opaque ID.** `ticket_id`, `event_id` and
  a `version` counter are packed into a fixed 36-byte struct and signed with
  Ed25519, giving a 100-byte payload, base64url-encoded with padding stripped. A
  scanner (a later day) can verify the signature offline — useful at a venue with
  flaky connectivity — before ever hitting the database. Ed25519 over HMAC because
  the signing key only needs to live on the backend; nothing about verification
  requires a shared secret.
- **Verification is two layers, deliberately kept apart.** `signing.py` only checks
  the signature and payload shape — it has no idea what a `Ticket` row is.
  `services.verify_ticket_qr` does the DB-backed check on top: looks the ticket up
  by id, confirms the `event_id` matches, and compares `version` against the row's
  current value. A cryptographically valid but stale QR code (because the ticket
  was reissued, a feature this project doesn't build yet but the `version` column
  already anticipates) fails at this second layer with a distinct
  `StaleTicketVersionError`, not a generic "invalid signature."
- **Issuance is idempotent and keyed off the domain event, not a direct call from
  the payment flow.** `apps.tickets` registers `handle_order_paid` against the
  existing `OrderPaid` event (`apps/payments/events.py`) the same way Day 12's
  realtime consumer registers against seat-map events — `apps.payments` has no idea
  `apps.tickets` exists. `issue_tickets_for_order` checks for already-issued tickets
  first and returns them unchanged, so a redelivered event (the outbox drains at
  most once per row, but nothing stops a bug from calling the service twice) can't
  double-issue.
- **PDF generation and email are separate, chained Celery tasks, not one task.**
  `issue_tickets_for_order_task` fans out one `generate_ticket_pdf_task` per ticket;
  each of those `.delay()`s its own `send_ticket_email_task` once the PDF is saved.
  Splitting them means a transient failure in email delivery retries just the email
  step, not a full PDF re-render, and `pdf_ready` on the API can go true before the
  email send even starts.
- **A new `FileStorage` port (`apps/common/storage.py`), not a one-off call to
  Django's storage API.** Mirrors `EmailSender` and `PaymentGateway`: a `Protocol`,
  a `LocalFileStorage` real adapter, a `FakeFileStorage` in-memory adapter, switched
  by `FILE_STORAGE_BACKEND` (`"fake"` in tests). Ticket PDFs are the first thing in
  this codebase that writes a file, so there was no existing seam to reuse.
- **`EmailSender.send` gained an optional `attachments` parameter instead of a new
  method.** Every existing caller (`accounts`, `organizations`) passes none and is
  unaffected; `SMTPEmailSender` now builds an `EmailMessage` and attaches each one,
  `FakeEmailSender` records them on `sent_messages` so tests can assert on the PDF
  bytes without touching a filesystem.

## Consequences
- The signing private key (`TICKET_SIGNING_PRIVATE_KEY`) has a dev-only default
  committed to `base.py`, same as `DJANGO_SECRET_KEY` — any real deployment must
  override it.
- `version` on `Ticket` is currently always `1`; nothing in this day bumps it. It
  exists now so a future reissue/transfer feature doesn't need a migration plus a
  QR-format change at the same time.
- Acceptance: `apps/tickets/tests/test_tasks.py` drives the full pipeline through
  `dispatch(OrderPaid(...))` and asserts a ticket row, a stored PDF, and exactly one
  sent email with one PDF attachment — not three separate tasks asserted in
  isolation, so a wiring mistake between them would show up as a failing test here.
