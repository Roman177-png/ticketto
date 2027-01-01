import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.events.models import Event
from apps.organizations.models import Organization
from apps.tickets.models import Ticket
from apps.tickets.services import qr_payload_for


def _client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _manifest_url(organization: Organization, event: Event) -> str:
    return f"/api/organizations/{organization.id}/events/{event.id}/checkin/manifest/"


def _sync_url(organization: Organization, event: Event) -> str:
    return f"/api/organizations/{organization.id}/events/{event.id}/checkin/sync/"


@pytest.mark.django_db
def test_manifest_requires_authentication(organization: Organization, on_sale_event: Event) -> None:
    response = APIClient().get(_manifest_url(organization, on_sale_event))

    assert response.status_code == 401


@pytest.mark.django_db
def test_manifest_is_refused_to_a_non_member(
    organization: Organization, on_sale_event: Event
) -> None:
    outsider = register_user(email="outsider@example.com", password="a-strong-password-1")

    response = _client_for(outsider).get(_manifest_url(organization, on_sale_event))

    assert response.status_code == 404


@pytest.mark.django_db
def test_manifest_lists_the_public_key_and_every_ticket(
    organization: Organization, on_sale_event: Event, tickets: list[Ticket], scanner: User
) -> None:
    response = _client_for(scanner).get(_manifest_url(organization, on_sale_event))

    assert response.status_code == 200
    assert response.data["public_key"]
    assert {t["id"] for t in response.data["tickets"]} == {str(t.id) for t in tickets}


@pytest.mark.django_db
def test_sync_accepts_a_valid_scan(
    organization: Organization, on_sale_event: Event, tickets: list[Ticket], scanner: User
) -> None:
    ticket = tickets[0]
    response = _client_for(scanner).post(
        _sync_url(organization, on_sale_event),
        {
            "device_id": "gate-1",
            "scans": [
                {
                    "client_scan_id": "11111111-1111-1111-1111-111111111111",
                    "qr_payload": qr_payload_for(ticket=ticket),
                    "scanned_at": "2027-06-01T19:00:00Z",
                }
            ],
        },
        format="json",
    )

    assert response.status_code == 200
    assert response.data[0]["result"] == "accepted"
    assert response.data[0]["ticket_id"] == str(ticket.id)
    assert ticket.seat is not None
    assert response.data[0]["row_name"] == ticket.seat.row.name


@pytest.mark.django_db
def test_sync_is_refused_to_a_non_member(
    organization: Organization, on_sale_event: Event, tickets: list[Ticket]
) -> None:
    outsider = register_user(email="outsider@example.com", password="a-strong-password-1")

    response = _client_for(outsider).post(
        _sync_url(organization, on_sale_event),
        {"device_id": "gate-1", "scans": []},
        format="json",
    )

    assert response.status_code == 404
