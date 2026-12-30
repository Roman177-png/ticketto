from datetime import UTC, datetime

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.analytics.tests.conftest import make_paid_order
from apps.events.models import Event
from apps.organizations.models import Organization
from apps.venues.models import Seat


def _client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
def test_overview_requires_authentication(organization: Organization, event: Event) -> None:
    url = f"/api/organizations/{organization.id}/events/{event.id}/analytics/overview/"

    response = APIClient().get(url)

    assert response.status_code == 401


@pytest.mark.django_db
def test_owner_can_see_the_overview(
    organization: Organization, owner: User, on_sale_event: Event, buyer: User
) -> None:
    seats = list(Seat.objects.filter(event_seats__event=on_sale_event).order_by("label"))
    make_paid_order(
        event=on_sale_event, buyer=buyer, seat=seats[0], created_at=datetime(2027, 1, 1, tzinfo=UTC)
    )

    url = f"/api/organizations/{organization.id}/events/{on_sale_event.id}/analytics/overview/"
    response = _client_for(owner).get(url)

    assert response.status_code == 200
    assert "sales_over_time" in response.data
    assert "revenue_per_tier" in response.data
    assert "checkin_rate" in response.data


@pytest.mark.django_db
def test_non_managing_member_cannot_see_the_overview(
    organization: Organization, event: Event
) -> None:
    outsider = register_user(email="outsider@example.com", password="a-strong-password-1")
    url = f"/api/organizations/{organization.id}/events/{event.id}/analytics/overview/"

    response = _client_for(outsider).get(url)

    assert response.status_code in (403, 404)


@pytest.mark.django_db
def test_owner_can_see_seat_occupancy(
    organization: Organization, owner: User, on_sale_event: Event
) -> None:
    url = (
        f"/api/organizations/{organization.id}/events/{on_sale_event.id}"
        "/analytics/seat-occupancy/"
    )
    response = _client_for(owner).get(url)

    assert response.status_code == 200
    assert len(response.data) == 4


@pytest.mark.django_db
def test_owner_can_export_orders_as_csv(
    organization: Organization, owner: User, on_sale_event: Event, buyer: User
) -> None:
    seats = list(Seat.objects.filter(event_seats__event=on_sale_event).order_by("label"))
    make_paid_order(
        event=on_sale_event, buyer=buyer, seat=seats[0], created_at=datetime(2027, 1, 1, tzinfo=UTC)
    )

    url = (
        f"/api/organizations/{organization.id}/events/{on_sale_event.id}"
        "/analytics/orders-export/"
    )
    response = _client_for(owner).get(url)

    assert response.status_code == 200
    assert response["Content-Type"] == "text/csv"
    body = b"".join(response.streaming_content).decode()  # type: ignore[attr-defined]
    assert body.count("\r\n") == 2
    assert "order_id" in body
