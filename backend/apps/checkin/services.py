import uuid
from dataclasses import dataclass
from datetime import datetime

from django.db import transaction

from apps.accounts.models import User
from apps.checkin.models import CheckIn
from apps.checkin.selectors import get_check_in_by_client_scan_id
from apps.events.models import Event
from apps.tickets.models import Ticket
from apps.tickets.signing import (
    InvalidTicketSignatureError,
    MalformedTicketPayloadError,
    decode_and_verify_qr_payload,
)


@dataclass(frozen=True, slots=True)
class ScanInput:
    client_scan_id: uuid.UUID
    qr_payload: str
    device_id: str
    scanned_at: datetime


@dataclass(frozen=True, slots=True)
class ScanOutcome:
    client_scan_id: uuid.UUID
    result: str
    reason: str
    ticket_id: uuid.UUID | None
    row_name: str | None
    seat_label: str | None


def sync_scan_batch(*, event: Event, scanner: User, scans: list[ScanInput]) -> list[ScanOutcome]:
    # Processing earliest-scanned-first makes "first scan wins" hold regardless of the
    # order scans happen to arrive in the sync batch (offline queues drain out of order).
    return [
        _process_scan(event=event, scanner=scanner, scan=scan)
        for scan in sorted(scans, key=lambda s: s.scanned_at)
    ]


def _outcome(check_in: CheckIn) -> ScanOutcome:
    ticket = check_in.ticket
    return ScanOutcome(
        client_scan_id=check_in.client_scan_id,
        result=check_in.result,
        reason=check_in.reason,
        ticket_id=ticket.id if ticket else None,
        row_name=ticket.seat.row.name if ticket and ticket.seat else None,
        seat_label=ticket.seat.label if ticket and ticket.seat else None,
    )


def _reject(
    *,
    event: Event,
    scanner: User,
    scan: ScanInput,
    ticket: Ticket | None,
    result: str,
    reason: str,
) -> ScanOutcome:
    check_in = CheckIn.objects.create(
        event=event,
        ticket=ticket,
        scanned_by=scanner,
        device_id=scan.device_id,
        client_scan_id=scan.client_scan_id,
        scanned_at=scan.scanned_at,
        result=result,
        reason=reason,
    )
    return _outcome(check_in)


@transaction.atomic
def _process_scan(*, event: Event, scanner: User, scan: ScanInput) -> ScanOutcome:
    existing = get_check_in_by_client_scan_id(client_scan_id=scan.client_scan_id)
    if existing is not None:
        return _outcome(existing)

    try:
        claims = decode_and_verify_qr_payload(scan.qr_payload)
    except (InvalidTicketSignatureError, MalformedTicketPayloadError):
        return _reject(
            event=event,
            scanner=scanner,
            scan=scan,
            ticket=None,
            result=CheckIn.Result.INVALID,
            reason="bad_signature",
        )

    ticket = (
        Ticket.objects.select_for_update(of=("self",))
        .select_related("seat__row")
        .filter(id=claims.ticket_id)
        .first()
    )
    if ticket is None:
        return _reject(
            event=event,
            scanner=scanner,
            scan=scan,
            ticket=None,
            result=CheckIn.Result.INVALID,
            reason="unknown_ticket",
        )

    if ticket.event_id != event.id or claims.event_id != event.id:
        return _reject(
            event=event,
            scanner=scanner,
            scan=scan,
            ticket=ticket,
            result=CheckIn.Result.INVALID,
            reason="wrong_event",
        )

    if ticket.version != claims.version:
        return _reject(
            event=event,
            scanner=scanner,
            scan=scan,
            ticket=ticket,
            result=CheckIn.Result.INVALID,
            reason="stale_version",
        )

    if ticket.status != Ticket.Status.VALID:
        return _reject(
            event=event,
            scanner=scanner,
            scan=scan,
            ticket=ticket,
            result=CheckIn.Result.INVALID,
            reason="revoked",
        )

    accepted = (
        CheckIn.objects.select_for_update()
        .filter(ticket=ticket, result=CheckIn.Result.ACCEPTED)
        .first()
    )

    if accepted is None:
        check_in = CheckIn.objects.create(
            event=event,
            ticket=ticket,
            scanned_by=scanner,
            device_id=scan.device_id,
            client_scan_id=scan.client_scan_id,
            scanned_at=scan.scanned_at,
            result=CheckIn.Result.ACCEPTED,
            reason="",
        )
        return _outcome(check_in)

    if scan.scanned_at >= accepted.scanned_at:
        reason = (
            "duplicate_same_gate"
            if accepted.device_id == scan.device_id
            else "duplicate_other_gate"
        )
        return _reject(
            event=event,
            scanner=scanner,
            scan=scan,
            ticket=ticket,
            result=CheckIn.Result.DUPLICATE,
            reason=reason,
        )

    # This scan actually happened before the one already marked accepted — a device
    # that was offline is only syncing now. The earlier scan wins; demote the other.
    accepted.result = CheckIn.Result.DUPLICATE
    accepted.reason = (
        "duplicate_same_gate" if accepted.device_id == scan.device_id else "duplicate_other_gate"
    )
    accepted.save(update_fields=["result", "reason"])

    check_in = CheckIn.objects.create(
        event=event,
        ticket=ticket,
        scanned_by=scanner,
        device_id=scan.device_id,
        client_scan_id=scan.client_scan_id,
        scanned_at=scan.scanned_at,
        result=CheckIn.Result.ACCEPTED,
        reason="",
    )
    return _outcome(check_in)
