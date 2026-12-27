import uuid

import pytest

from apps.common.exceptions import NotFoundError, ValidationError
from apps.orders.models import Order
from apps.tickets.models import Ticket
from apps.tickets.services import (
    StaleTicketVersionError,
    issue_tickets_for_order,
    qr_payload_for,
    verify_ticket_qr,
)
from apps.tickets.signing import build_qr_payload


@pytest.mark.django_db
def test_issue_tickets_creates_one_per_order_item(paid_order: Order) -> None:
    tickets = issue_tickets_for_order(order=paid_order)

    assert len(tickets) == paid_order.items.count()
    assert all(ticket.owner_id == paid_order.buyer_id for ticket in tickets)
    assert all(ticket.status == Ticket.Status.VALID for ticket in tickets)


@pytest.mark.django_db
def test_issuing_twice_is_idempotent(paid_order: Order) -> None:
    first = issue_tickets_for_order(order=paid_order)
    second = issue_tickets_for_order(order=paid_order)

    assert {t.id for t in first} == {t.id for t in second}
    assert Ticket.objects.filter(order=paid_order).count() == len(first)


@pytest.mark.django_db
def test_issuing_rejects_an_order_that_is_not_paid(paid_order: Order) -> None:
    paid_order.status = Order.Status.AWAITING_PAYMENT
    paid_order.save(update_fields=["status"])

    with pytest.raises(ValidationError):
        issue_tickets_for_order(order=paid_order)


@pytest.mark.django_db
def test_verify_ticket_qr_returns_the_ticket(paid_order: Order) -> None:
    ticket = issue_tickets_for_order(order=paid_order)[0]
    payload = qr_payload_for(ticket=ticket)

    verified = verify_ticket_qr(payload=payload)

    assert verified.id == ticket.id


@pytest.mark.django_db
def test_verify_ticket_qr_rejects_a_stale_version(paid_order: Order) -> None:
    ticket = issue_tickets_for_order(order=paid_order)[0]
    payload = qr_payload_for(ticket=ticket)

    # Simulate a reissue (a transfer, a later day) bumping the version in the DB.
    Ticket.objects.filter(id=ticket.id).update(version=2)

    with pytest.raises(StaleTicketVersionError):
        verify_ticket_qr(payload=payload)


@pytest.mark.django_db
def test_verify_ticket_qr_rejects_an_unknown_ticket_id() -> None:
    payload = build_qr_payload(ticket_id=uuid.uuid4(), event_id=uuid.uuid4(), version=1)

    with pytest.raises(NotFoundError):
        verify_ticket_qr(payload=payload)
