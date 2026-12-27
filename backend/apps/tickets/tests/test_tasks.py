import uuid

import pytest

from apps.common.email import fake_email_sender
from apps.common.events import dispatch
from apps.common.storage import fake_file_storage
from apps.orders.models import Order
from apps.payments.events import OrderPaid
from apps.tickets.models import Ticket


@pytest.mark.django_db
def test_order_paid_event_drives_the_full_issuance_pipeline(paid_order: Order) -> None:
    dispatch(OrderPaid(order_id=paid_order.id))

    ticket = Ticket.objects.get(order=paid_order)
    assert ticket.pdf_path
    assert fake_file_storage.exists(path=ticket.pdf_path)
    assert ticket.pdf_generated_at is not None
    assert ticket.emailed_at is not None

    [message] = fake_email_sender.sent_messages
    assert message["to"] == paid_order.buyer.email
    [attachment] = message["attachments"]
    assert attachment.filename == f"ticket-{ticket.id}.pdf"
    assert attachment.content.startswith(b"%PDF")


@pytest.mark.django_db
def test_order_paid_event_for_an_unknown_order_is_a_no_op() -> None:
    dispatch(OrderPaid(order_id=uuid.uuid4()))

    assert Ticket.objects.count() == 0
