from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.common.money import Money
from apps.events.models import Event
from apps.events.services import create_ticket_type, transition_event


@pytest.mark.django_db(transaction=True)
def test_public_list_is_anonymous_and_hides_draft_events(on_sale_event: Event) -> None:
    client = APIClient()

    response = client.get("/api/catalog/events/")

    assert response.status_code == 200
    assert [event["name"] for event in response.data["results"]] == ["Summer Concert"]


@pytest.mark.django_db(transaction=True)
def test_public_list_cache_invalidates_when_a_ticket_type_is_added(on_sale_event: Event) -> None:
    client = APIClient()

    first = client.get("/api/catalog/events/")
    assert first.data["results"][0]["min_price"] is None

    create_ticket_type(
        event=on_sale_event, name="GA", price=Money(Decimal("42.00"), "USD"), color="#112233"
    )

    second = client.get("/api/catalog/events/")
    assert second.data["results"][0]["min_price"] == "42.00"


@pytest.mark.django_db(transaction=True)
def test_public_detail_cache_invalidates_on_transition(on_sale_event: Event) -> None:
    client = APIClient()
    url = f"/api/catalog/events/{on_sale_event.id}/"

    first = client.get(url)
    assert first.data["status"] == Event.Status.ON_SALE

    transition_event(event=on_sale_event, to_status=Event.Status.SOLD_OUT)

    second = client.get(url)
    assert second.data["status"] == Event.Status.SOLD_OUT


@pytest.mark.django_db(transaction=True)
def test_public_detail_hides_cancelled_event(on_sale_event: Event) -> None:
    client = APIClient()
    transition_event(event=on_sale_event, to_status=Event.Status.CANCELLED)

    response = client.get(f"/api/catalog/events/{on_sale_event.id}/")

    assert response.status_code == 404


@pytest.mark.django_db(transaction=True)
def test_public_list_rejects_unknown_category(on_sale_event: Event) -> None:
    client = APIClient()

    response = client.get("/api/catalog/events/?category=not-a-real-category")

    assert response.status_code == 400
