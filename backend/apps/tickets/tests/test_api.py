import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.common.events import dispatch
from apps.orders.models import Order
from apps.payments.events import OrderPaid
from apps.tickets.models import Ticket
from apps.tickets.services import issue_tickets_for_order


def _client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
def test_list_tickets_requires_authentication() -> None:
    response = APIClient().get("/api/tickets/")

    assert response.status_code == 401


@pytest.mark.django_db
def test_list_tickets_returns_only_the_buyers_own(paid_order: Order, buyer: User) -> None:
    issue_tickets_for_order(order=paid_order)
    outsider = register_user(email="outsider@example.com", password="a-strong-password-1")

    own = _client_for(buyer).get("/api/tickets/")
    others = _client_for(outsider).get("/api/tickets/")

    assert own.status_code == 200
    assert len(own.data) == paid_order.items.count()
    assert others.data == []


@pytest.mark.django_db
def test_ticket_detail_includes_a_qr_payload(paid_order: Order, buyer: User) -> None:
    ticket = issue_tickets_for_order(order=paid_order)[0]

    response = _client_for(buyer).get(f"/api/tickets/{ticket.id}/")

    assert response.status_code == 200
    assert response.data["qr_payload"]
    assert response.data["pdf_ready"] is False


@pytest.mark.django_db
def test_other_users_cannot_see_someones_ticket(paid_order: Order) -> None:
    ticket = issue_tickets_for_order(order=paid_order)[0]
    outsider = register_user(email="outsider@example.com", password="a-strong-password-1")

    response = _client_for(outsider).get(f"/api/tickets/{ticket.id}/")

    assert response.status_code == 404


@pytest.mark.django_db
def test_pdf_download_before_generation_is_not_found(paid_order: Order, buyer: User) -> None:
    ticket = issue_tickets_for_order(order=paid_order)[0]

    response = _client_for(buyer).get(f"/api/tickets/{ticket.id}/pdf/")

    assert response.status_code == 404


@pytest.mark.django_db
def test_pdf_download_after_the_full_pipeline(paid_order: Order, buyer: User) -> None:
    dispatch(OrderPaid(order_id=paid_order.id))
    ticket = Ticket.objects.get(order=paid_order)

    response = _client_for(buyer).get(f"/api/tickets/{ticket.id}/pdf/")

    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


@pytest.mark.django_db
def test_transfer_ticket_returns_the_recipients_email_and_no_qr_payload(
    paid_order: Order, buyer: User
) -> None:
    ticket = issue_tickets_for_order(order=paid_order)[0]
    recipient = register_user(email="recipient@example.com", password="a-strong-password-1")

    response = _client_for(buyer).post(
        f"/api/tickets/{ticket.id}/transfer/", {"to_email": recipient.email}
    )

    assert response.status_code == 200
    assert response.data["transferred_to"] == recipient.email
    assert "qr_payload" not in response.data


@pytest.mark.django_db
def test_transfer_ticket_requires_ownership(paid_order: Order) -> None:
    ticket = issue_tickets_for_order(order=paid_order)[0]
    outsider = register_user(email="outsider@example.com", password="a-strong-password-1")
    recipient = register_user(email="recipient@example.com", password="a-strong-password-1")

    response = _client_for(outsider).post(
        f"/api/tickets/{ticket.id}/transfer/", {"to_email": recipient.email}
    )

    assert response.status_code == 404
