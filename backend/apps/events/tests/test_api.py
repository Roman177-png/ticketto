from collections.abc import Callable
from typing import Any

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.events.models import Event
from apps.organizations.models import Membership, Organization
from apps.organizations.services import accept_invitation, invite_member
from apps.venues.models import Venue


def _client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _add_member(organization: Organization, owner: User, email: str, role: str) -> User:
    invitation = invite_member(organization=organization, email=email, role=role, invited_by=owner)
    user = register_user(email=email, password="a-strong-password-1")
    accept_invitation(token=invitation.token, user=user)
    return user


def _events_url(organization: Organization) -> str:
    return f"/api/organizations/{organization.id}/events/"


@pytest.fixture
def outsider() -> User:
    return register_user(email="outsider@example.com", password="a-strong-password-1")


@pytest.mark.django_db
def test_owner_can_create_event(organization: Organization, venue: Venue, owner: User) -> None:
    response = _client_for(owner).post(
        _events_url(organization),
        {
            "venue_id": str(venue.id),
            "name": "Concert",
            "starts_at": "2027-06-01T18:00:00Z",
            "ends_at": "2027-06-01T21:00:00Z",
        },
    )

    assert response.status_code == 201
    assert response.data["status"] == Event.Status.DRAFT


@pytest.mark.django_db
def test_scanner_cannot_create_event(organization: Organization, venue: Venue, owner: User) -> None:
    scanner = _add_member(organization, owner, "scanner@example.com", Membership.Role.SCANNER)

    response = _client_for(scanner).post(
        _events_url(organization),
        {
            "venue_id": str(venue.id),
            "name": "Concert",
            "starts_at": "2027-06-01T18:00:00Z",
            "ends_at": "2027-06-01T21:00:00Z",
        },
    )

    assert response.status_code == 403


@pytest.mark.django_db
def test_outsider_cannot_see_event(
    organization: Organization, event: Event, outsider: User
) -> None:
    response = _client_for(outsider).get(f"{_events_url(organization)}{event.id}/")

    assert response.status_code == 404


@pytest.mark.django_db
def test_member_can_list_events(organization: Organization, event: Event, owner: User) -> None:
    response = _client_for(owner).get(_events_url(organization))

    assert response.status_code == 200
    assert [item["id"] for item in response.data["results"]] == [str(event.id)]


@pytest.mark.django_db
def test_events_can_be_filtered_by_status(
    organization: Organization, venue: Venue, event: Event, owner: User
) -> None:
    other = Event.objects.create(
        organization=organization,
        venue=venue,
        name="Winter Gala",
        starts_at="2027-12-01T18:00:00Z",
        ends_at="2027-12-01T21:00:00Z",
        status=Event.Status.PUBLISHED,
    )

    response = _client_for(owner).get(_events_url(organization), {"status": "published"})

    assert response.status_code == 200
    assert [item["id"] for item in response.data["results"]] == [str(other.id)]


@pytest.mark.django_db
def test_events_can_be_searched_by_name(
    organization: Organization, venue: Venue, event: Event, owner: User
) -> None:
    Event.objects.create(
        organization=organization,
        venue=venue,
        name="Winter Gala",
        starts_at="2027-12-01T18:00:00Z",
        ends_at="2027-12-01T21:00:00Z",
    )

    response = _client_for(owner).get(_events_url(organization), {"search": "summer"})

    assert response.status_code == 200
    assert [item["id"] for item in response.data["results"]] == [str(event.id)]


@pytest.mark.django_db
def test_events_reject_unknown_ordering_field(
    organization: Organization, event: Event, owner: User
) -> None:
    response = _client_for(owner).get(_events_url(organization), {"ordering": "venue_id"})

    assert response.status_code == 400


@pytest.mark.django_db
def test_owner_can_transition_event(organization: Organization, event: Event, owner: User) -> None:
    response = _client_for(owner).post(
        f"{_events_url(organization)}{event.id}/transition/", {"to_status": "published"}
    )

    assert response.status_code == 200
    assert response.data["status"] == "published"


@pytest.mark.django_db
def test_invalid_transition_returns_409(
    organization: Organization, event: Event, owner: User
) -> None:
    response = _client_for(owner).post(
        f"{_events_url(organization)}{event.id}/transition/", {"to_status": "on_sale"}
    )

    assert response.status_code == 409


@pytest.mark.django_db
def test_scanner_cannot_transition_event(
    organization: Organization, event: Event, owner: User
) -> None:
    scanner = _add_member(organization, owner, "scanner@example.com", Membership.Role.SCANNER)

    response = _client_for(scanner).post(
        f"{_events_url(organization)}{event.id}/transition/", {"to_status": "published"}
    )

    assert response.status_code == 403


@pytest.mark.django_db
def test_create_ticket_type_and_assign_seats(
    organization: Organization, event: Event, venue: Venue, owner: User
) -> None:
    client = _client_for(owner)
    base_url = f"{_events_url(organization)}{event.id}"

    tier_response = client.post(
        f"{base_url}/ticket-types/",
        {"name": "VIP", "price_amount": "150.00", "price_currency": "PLN", "color": "#ff0000"},
    )
    assert tier_response.status_code == 201
    ticket_type_id = tier_response.data["id"]

    section = venue.sections.first()
    assert section is not None
    row = section.rows.first()
    assert row is not None
    seat = row.seats.first()
    assert seat is not None
    seats_response = client.post(
        f"{base_url}/ticket-types/{ticket_type_id}/seats/", {"seat_ids": [str(seat.id)]}
    )
    assert seats_response.status_code == 204

    assignments_response = client.get(f"{base_url}/price-assignments/")
    assert assignments_response.status_code == 200
    assigned_seat_ids = {item["seat_id"] for item in assignments_response.data}
    assert assigned_seat_ids == {str(seat.id)}


@pytest.mark.django_db
def test_create_general_admission_ticket_type(
    organization: Organization, event: Event, owner: User
) -> None:
    response = _client_for(owner).post(
        f"{_events_url(organization)}{event.id}/ticket-types/",
        {
            "name": "Lawn",
            "price_amount": "25.00",
            "price_currency": "PLN",
            "color": "#00ff00",
            "capacity": 100,
        },
    )

    assert response.status_code == 201
    assert response.data["capacity"] == 100


@pytest.mark.django_db
def test_ticket_type_rejects_invalid_color(
    organization: Organization, event: Event, owner: User
) -> None:
    response = _client_for(owner).post(
        f"{_events_url(organization)}{event.id}/ticket-types/",
        {"name": "VIP", "price_amount": "150.00", "price_currency": "PLN", "color": "red"},
    )

    assert response.status_code == 400


@pytest.mark.django_db(transaction=True)
def test_inventory_endpoint_reports_summary_after_publish(
    organization: Organization,
    event: Event,
    owner: User,
    django_capture_on_commit_callbacks: Callable[..., Any],
) -> None:
    client = _client_for(owner)
    with django_capture_on_commit_callbacks(execute=True):
        client.post(
            f"{_events_url(organization)}{event.id}/transition/", {"to_status": "published"}
        )

    response = client.get(f"{_events_url(organization)}{event.id}/inventory/")

    assert response.status_code == 200
    assert response.data["seats_total"] == 2
