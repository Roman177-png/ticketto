import uuid

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.events.models import Event
from apps.venues.models import Seat


def _client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _seats(on_sale_event: Event) -> list[Seat]:
    return list(Seat.objects.filter(event_seats__event=on_sale_event).order_by("label"))


@pytest.mark.django_db
def test_create_hold_requires_authentication(on_sale_event: Event) -> None:
    seat = _seats(on_sale_event)[0]

    response = APIClient().post(
        f"/api/events/{on_sale_event.id}/seat-holds/", {"seat_ids": [str(seat.id)]}
    )

    assert response.status_code == 401


@pytest.mark.django_db
def test_create_hold_returns_the_held_seats(on_sale_event: Event, buyer: User) -> None:
    seat = _seats(on_sale_event)[0]

    response = _client_for(buyer).post(
        f"/api/events/{on_sale_event.id}/seat-holds/", {"seat_ids": [str(seat.id)]}
    )

    assert response.status_code == 201
    assert response.data["status"] == "active"
    assert response.data["seat_ids"] == [str(seat.id)]


@pytest.mark.django_db
def test_create_hold_on_an_already_held_seat_conflicts(on_sale_event: Event, buyer: User) -> None:
    seat = _seats(on_sale_event)[0]
    other_buyer = register_user(email="other@example.com", password="a-strong-password-1")
    _client_for(other_buyer).post(
        f"/api/events/{on_sale_event.id}/seat-holds/", {"seat_ids": [str(seat.id)]}
    )

    response = _client_for(buyer).post(
        f"/api/events/{on_sale_event.id}/seat-holds/", {"seat_ids": [str(seat.id)]}
    )

    assert response.status_code == 409
    assert response.data["code"] == "seat_unavailable"


@pytest.mark.django_db
def test_create_hold_rejects_a_draft_event(event: Event, buyer: User) -> None:
    response = _client_for(buyer).post(
        f"/api/events/{event.id}/seat-holds/", {"seat_ids": [str(uuid.uuid4())]}
    )

    assert response.status_code == 404


@pytest.mark.django_db
def test_other_users_cannot_see_someones_hold(on_sale_event: Event, buyer: User) -> None:
    seat = _seats(on_sale_event)[0]
    created = _client_for(buyer).post(
        f"/api/events/{on_sale_event.id}/seat-holds/", {"seat_ids": [str(seat.id)]}
    )
    outsider = register_user(email="outsider@example.com", password="a-strong-password-1")

    response = _client_for(outsider).get(
        f"/api/events/{on_sale_event.id}/seat-holds/{created.data['id']}/"
    )

    assert response.status_code == 404


@pytest.mark.django_db
def test_extend_then_release_hold(on_sale_event: Event, buyer: User) -> None:
    seat = _seats(on_sale_event)[0]
    client = _client_for(buyer)
    created = client.post(
        f"/api/events/{on_sale_event.id}/seat-holds/", {"seat_ids": [str(seat.id)]}
    )
    url = f"/api/events/{on_sale_event.id}/seat-holds/{created.data['id']}/"

    extended = client.patch(url)
    assert extended.status_code == 200
    assert extended.data["expires_at"] > created.data["expires_at"]

    released = client.delete(url)
    assert released.status_code == 204

    second_hold = client.post(
        f"/api/events/{on_sale_event.id}/seat-holds/", {"seat_ids": [str(seat.id)]}
    )
    assert second_hold.status_code == 201
