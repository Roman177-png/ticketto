from collections.abc import Callable
from decimal import Decimal
from typing import Any

import pytest

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.common.money import Money
from apps.events.models import Event
from apps.events.services import assign_seats_to_tier, create_ticket_type, transition_event
from apps.inventory.services import generate_event_inventory, hold_seats
from apps.orders.models import Order
from apps.orders.selectors import get_cancellation_refund_report
from apps.orders.services import checkout_order, create_order_from_hold
from apps.organizations.models import Organization
from apps.payments.gateway import fake_payment_gateway
from apps.payments.models import Payment
from apps.payments.services import handle_webhook_event, start_payment
from apps.payments.tasks import drain_outbox_task
from apps.tickets.models import Ticket
from apps.venues.models import Seat, Venue


@pytest.fixture
def buyer() -> User:
    return register_user(email="buyer@example.com", password="a-strong-password-1")


@pytest.fixture(autouse=True)
def _reset_gateway() -> None:
    fake_payment_gateway.reset()


@pytest.mark.django_db(transaction=True)
def test_cancelling_an_event_refunds_paid_orders_and_revokes_tickets(
    organization: Organization,
    venue: Venue,
    event: Event,
    buyer: User,
    django_capture_on_commit_callbacks: Callable[..., Any],
) -> None:
    ticket_type = create_ticket_type(
        event=event, name="General", price=Money(Decimal("50.00"), "USD"), color="#c2540f"
    )
    with django_capture_on_commit_callbacks(execute=True):
        transition_event(event=event, to_status=Event.Status.PUBLISHED)
    event = transition_event(event=event, to_status=Event.Status.ON_SALE)
    generate_event_inventory(event=event)
    seats = list(Seat.objects.filter(event_seats__event=event).order_by("label"))
    assign_seats_to_tier(ticket_type=ticket_type, seats=seats)

    hold = hold_seats(event=event, user=buyer, seat_ids=[seats[0].id])
    order = create_order_from_hold(hold=hold, user=buyer)
    order = checkout_order(order=order, user=buyer)
    payment, _ = start_payment(
        order=order, user=buyer, success_url="https://app.test/s", cancel_url="https://app.test/c"
    )
    with django_capture_on_commit_callbacks(execute=True):
        handle_webhook_event(
            payload=(
                b'{"id": "evt_1", "type": "checkout.session.completed", '
                b'"session_id": "' + payment.provider_session_id.encode() + b'"}'
            ),
            signature="valid",
        )
        drain_outbox_task()
    ticket = Ticket.objects.get(order=order)
    order.refresh_from_db()
    assert order.status == Order.Status.PAID

    with django_capture_on_commit_callbacks(execute=True):
        transition_event(event=event, to_status=Event.Status.CANCELLED)

    order.refresh_from_db()
    payment.refresh_from_db()
    ticket.refresh_from_db()
    assert order.status == Order.Status.REFUNDED
    assert payment.status == Payment.Status.REFUNDED
    assert payment.provider_session_id in fake_payment_gateway.refunded_session_ids
    assert ticket.status == Ticket.Status.REVOKED

    report = get_cancellation_refund_report(event_id=event.id)
    assert report.total == 1
    assert report.refunded == 1
    assert report.pending == 0
