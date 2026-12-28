import threading
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from django.db import connection

from apps.accounts.models import User
from apps.checkin.models import CheckIn
from apps.checkin.services import ScanInput, sync_scan_batch
from apps.events.models import Event
from apps.events.services import create_event
from apps.organizations.models import Organization
from apps.tickets.models import Ticket
from apps.tickets.services import qr_payload_for
from apps.venues.models import Venue

NOW = datetime(2027, 6, 1, 19, 0, tzinfo=UTC)


def _scan(ticket: Ticket, *, device_id: str = "gate-1", scanned_at: datetime = NOW) -> ScanInput:
    return ScanInput(
        client_scan_id=uuid.uuid4(),
        qr_payload=qr_payload_for(ticket=ticket),
        device_id=device_id,
        scanned_at=scanned_at,
    )


@pytest.mark.django_db
def test_first_scan_of_a_valid_ticket_is_accepted(
    on_sale_event: Event, tickets: list[Ticket], scanner: User
) -> None:
    outcomes = sync_scan_batch(event=on_sale_event, scanner=scanner, scans=[_scan(tickets[0])])

    assert outcomes[0].result == CheckIn.Result.ACCEPTED
    assert outcomes[0].ticket_id == tickets[0].id


@pytest.mark.django_db
def test_rescanning_the_same_ticket_at_the_same_gate_is_a_duplicate(
    on_sale_event: Event, tickets: list[Ticket], scanner: User
) -> None:
    scan = _scan(tickets[0])
    sync_scan_batch(event=on_sale_event, scanner=scanner, scans=[scan])

    second = _scan(tickets[0], scanned_at=NOW + timedelta(seconds=5))
    outcomes = sync_scan_batch(event=on_sale_event, scanner=scanner, scans=[second])

    assert outcomes[0].result == CheckIn.Result.DUPLICATE
    assert outcomes[0].reason == "duplicate_same_gate"


@pytest.mark.django_db
def test_rescanning_at_a_different_gate_is_flagged_as_the_other_gate(
    on_sale_event: Event, tickets: list[Ticket], scanner: User
) -> None:
    sync_scan_batch(
        event=on_sale_event, scanner=scanner, scans=[_scan(tickets[0], device_id="gate-1")]
    )

    outcomes = sync_scan_batch(
        event=on_sale_event,
        scanner=scanner,
        scans=[_scan(tickets[0], device_id="gate-2", scanned_at=NOW + timedelta(seconds=5))],
    )

    assert outcomes[0].result == CheckIn.Result.DUPLICATE
    assert outcomes[0].reason == "duplicate_other_gate"


@pytest.mark.django_db
def test_an_earlier_offline_scan_that_syncs_late_wins_over_the_already_accepted_one(
    on_sale_event: Event, tickets: list[Ticket], scanner: User
) -> None:
    later = _scan(tickets[0], device_id="gate-2", scanned_at=NOW + timedelta(seconds=10))
    sync_scan_batch(event=on_sale_event, scanner=scanner, scans=[later])

    earlier = _scan(tickets[0], device_id="gate-1", scanned_at=NOW)
    outcomes = sync_scan_batch(event=on_sale_event, scanner=scanner, scans=[earlier])

    assert outcomes[0].result == CheckIn.Result.ACCEPTED
    assert (
        CheckIn.objects.get(client_scan_id=later.client_scan_id).result == CheckIn.Result.DUPLICATE
    )


@pytest.mark.django_db
def test_sync_is_idempotent_on_client_scan_id(
    on_sale_event: Event, tickets: list[Ticket], scanner: User
) -> None:
    scan = _scan(tickets[0])

    first = sync_scan_batch(event=on_sale_event, scanner=scanner, scans=[scan])
    second = sync_scan_batch(event=on_sale_event, scanner=scanner, scans=[scan])

    assert first[0].result == second[0].result == CheckIn.Result.ACCEPTED
    assert CheckIn.objects.filter(client_scan_id=scan.client_scan_id).count() == 1


@pytest.mark.django_db
def test_revoked_ticket_is_rejected(
    on_sale_event: Event, tickets: list[Ticket], scanner: User
) -> None:
    ticket = tickets[0]
    ticket.status = Ticket.Status.REVOKED
    ticket.save(update_fields=["status"])

    outcomes = sync_scan_batch(event=on_sale_event, scanner=scanner, scans=[_scan(ticket)])

    assert outcomes[0].result == CheckIn.Result.INVALID
    assert outcomes[0].reason == "revoked"


@pytest.mark.django_db
def test_a_reissued_ticket_with_a_stale_qr_version_is_rejected(
    on_sale_event: Event, tickets: list[Ticket], scanner: User
) -> None:
    ticket = tickets[0]
    payload = qr_payload_for(ticket=ticket)
    ticket.version = 2
    ticket.save(update_fields=["version"])

    outcomes = sync_scan_batch(
        event=on_sale_event,
        scanner=scanner,
        scans=[
            ScanInput(
                client_scan_id=uuid.uuid4(), qr_payload=payload, device_id="gate-1", scanned_at=NOW
            )
        ],
    )

    assert outcomes[0].result == CheckIn.Result.INVALID
    assert outcomes[0].reason == "stale_version"


@pytest.mark.django_db
def test_a_ticket_scanned_at_the_wrong_event_is_rejected(
    on_sale_event: Event,
    tickets: list[Ticket],
    scanner: User,
    organization: Organization,
    venue: Venue,
) -> None:
    other_event = create_event(
        organization=organization,
        venue=venue,
        name="Other Show",
        starts_at=on_sale_event.starts_at,
        ends_at=on_sale_event.ends_at,
    )

    outcomes = sync_scan_batch(event=other_event, scanner=scanner, scans=[_scan(tickets[0])])

    assert outcomes[0].result == CheckIn.Result.INVALID
    assert outcomes[0].reason == "wrong_event"


@pytest.mark.django_db
def test_garbage_payload_is_rejected_as_invalid(
    on_sale_event: Event, tickets: list[Ticket], scanner: User
) -> None:
    outcomes = sync_scan_batch(
        event=on_sale_event,
        scanner=scanner,
        scans=[
            ScanInput(
                client_scan_id=uuid.uuid4(),
                qr_payload="not-a-real-payload",
                device_id="gate-1",
                scanned_at=NOW,
            )
        ],
    )

    assert outcomes[0].result == CheckIn.Result.INVALID
    assert outcomes[0].reason == "bad_signature"


@pytest.mark.django_db(transaction=True)
def test_concurrent_scans_of_the_same_ticket_at_two_gates_accept_exactly_one(
    on_sale_event: Event, tickets: list[Ticket], scanner: User
) -> None:
    ticket = tickets[0]
    results: list[str] = [""] * 2

    def scan_at_gate(index: int, device_id: str) -> None:
        try:
            # Same scanned_at for both: this is two gates scanning at the same instant,
            # not the offline-reorder case (covered separately) where an earlier scan
            # syncing late legitimately demotes an already-accepted later one.
            outcomes = sync_scan_batch(
                event=on_sale_event,
                scanner=scanner,
                scans=[_scan(ticket, device_id=device_id, scanned_at=NOW)],
            )
            results[index] = outcomes[0].result
        finally:
            connection.close()

    threads = [
        threading.Thread(target=scan_at_gate, args=(0, "gate-1")),
        threading.Thread(target=scan_at_gate, args=(1, "gate-2")),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert results.count(CheckIn.Result.ACCEPTED) == 1
    assert CheckIn.objects.filter(ticket=ticket, result=CheckIn.Result.ACCEPTED).count() == 1
