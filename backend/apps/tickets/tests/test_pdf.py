import pytest

from apps.orders.models import Order
from apps.tickets.pdf import render_ticket_pdf
from apps.tickets.services import issue_tickets_for_order


@pytest.mark.django_db
def test_render_ticket_pdf_produces_a_pdf(paid_order: Order) -> None:
    ticket = issue_tickets_for_order(order=paid_order)[0]

    pdf_bytes = render_ticket_pdf(ticket=ticket)

    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 500
