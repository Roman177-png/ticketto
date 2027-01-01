from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.events.models import Event
from apps.resale.models import Listing
from apps.resale.services import create_listing
from apps.tickets.models import Ticket


def _client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
def test_seller_can_create_a_listing(ticket: Ticket, seller: User) -> None:
    response = _client_for(seller).post(
        "/api/resale/listings/", {"ticket_id": str(ticket.id), "price_amount": "40.00"}
    )

    assert response.status_code == 201
    assert response.data["price_amount"] == "40.00"
    assert Listing.objects.filter(ticket=ticket, seller=seller).exists()


@pytest.mark.django_db
def test_creating_a_listing_above_face_value_is_rejected(ticket: Ticket, seller: User) -> None:
    response = _client_for(seller).post(
        "/api/resale/listings/", {"ticket_id": str(ticket.id), "price_amount": "999.00"}
    )

    assert response.status_code == 400


@pytest.mark.django_db
def test_listing_a_ticket_you_do_not_own_is_rejected(ticket: Ticket) -> None:
    outsider = register_user(email="outsider@example.com", password="a-strong-password-1")

    response = _client_for(outsider).post(
        "/api/resale/listings/", {"ticket_id": str(ticket.id), "price_amount": "40.00"}
    )

    assert response.status_code in (403, 404)


@pytest.mark.django_db
def test_listing_an_event_requires_event_id(on_sale_event: Event, seller: User) -> None:
    response = _client_for(seller).get("/api/resale/listings/")

    assert response.status_code == 400


@pytest.mark.django_db
def test_listing_an_event_returns_only_active_listings(
    ticket: Ticket, seller: User, on_sale_event: Event
) -> None:
    create_listing(ticket=ticket, seller=seller, price_amount=Decimal("40.00"))

    response = _client_for(seller).get(
        "/api/resale/listings/", {"event_id": str(on_sale_event.id)}
    )

    assert response.status_code == 200
    assert len(response.data) == 1
    assert ticket.seat is not None
    assert response.data[0]["seat_label"] == ticket.seat.label


@pytest.mark.django_db
def test_seller_can_cancel_their_own_listing(ticket: Ticket, seller: User) -> None:
    listing = create_listing(ticket=ticket, seller=seller, price_amount=Decimal("40.00"))

    response = _client_for(seller).delete(f"/api/resale/listings/{listing.id}/")

    assert response.status_code == 200
    assert response.data["status"] == "cancelled"


@pytest.mark.django_db
def test_buyer_can_purchase_a_listing_and_get_back_an_order(
    ticket: Ticket, seller: User, buyer: User
) -> None:
    listing = create_listing(ticket=ticket, seller=seller, price_amount=Decimal("40.00"))

    response = _client_for(buyer).post(f"/api/resale/listings/{listing.id}/purchase/")

    assert response.status_code == 201
    assert response.data["total_amount"] == "40.00"
