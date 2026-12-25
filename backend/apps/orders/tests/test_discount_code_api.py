from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.events.models import Event
from apps.orders.models import DiscountCode
from apps.organizations.models import Organization


def _client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _payload() -> dict:
    now = timezone.now()
    return {
        "code": "LAUNCH20",
        "kind": "percentage",
        "percent_off": 20,
        "max_uses": 100,
        "valid_from": now.isoformat(),
        "valid_until": (now + timedelta(days=30)).isoformat(),
    }


@pytest.mark.django_db
def test_owner_can_create_a_discount_code(
    organization: Organization, owner: User, event: Event
) -> None:
    url = f"/api/organizations/{organization.id}/events/{event.id}/discount-codes/"

    response = _client_for(owner).post(url, _payload())

    assert response.status_code == 201
    assert response.data["code"] == "LAUNCH20"
    assert DiscountCode.objects.filter(event=event, code="LAUNCH20").exists()


@pytest.mark.django_db
def test_non_managing_member_cannot_create_a_discount_code(
    organization: Organization, event: Event
) -> None:
    outsider = register_user(email="outsider@example.com", password="a-strong-password-1")
    url = f"/api/organizations/{organization.id}/events/{event.id}/discount-codes/"

    response = _client_for(outsider).post(url, _payload())

    assert response.status_code in (403, 404)
