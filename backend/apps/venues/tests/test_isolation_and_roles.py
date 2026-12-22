import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.organizations.models import Membership, Organization
from apps.organizations.services import accept_invitation, invite_member
from apps.venues.models import Venue
from apps.venues.services import import_venue_layout


def _client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _add_member(organization: Organization, owner: User, email: str, role: str) -> User:
    invitation = invite_member(organization=organization, email=email, role=role, invited_by=owner)
    user = register_user(email=email, password="a-strong-password-1")
    accept_invitation(token=invitation.token, user=user)
    return user


@pytest.fixture
def outsider() -> User:
    return register_user(email="outsider@example.com", password="a-strong-password-1")


@pytest.mark.django_db
def test_venue_list_excludes_other_organizations(
    organization: Organization, venue: Venue, outsider: User
) -> None:
    response = _client_for(outsider).get(f"/api/organizations/{organization.id}/venues/")

    assert response.status_code == 404


@pytest.mark.django_db
def test_venue_detail_not_found_for_outsider(
    organization: Organization, venue: Venue, outsider: User
) -> None:
    response = _client_for(outsider).get(f"/api/organizations/{organization.id}/venues/{venue.id}/")

    assert response.status_code == 404


@pytest.mark.django_db
def test_venue_layout_not_found_for_outsider(
    organization: Organization, venue: Venue, outsider: User
) -> None:
    response = _client_for(outsider).get(
        f"/api/organizations/{organization.id}/venues/{venue.id}/layout/"
    )

    assert response.status_code == 404


@pytest.mark.django_db
def test_member_can_list_venues(organization: Organization, venue: Venue, owner: User) -> None:
    response = _client_for(owner).get(f"/api/organizations/{organization.id}/venues/")

    assert response.status_code == 200
    assert [item["id"] for item in response.data] == [str(venue.id)]


@pytest.mark.django_db
def test_scanner_cannot_create_venue(organization: Organization, owner: User) -> None:
    scanner = _add_member(organization, owner, "scanner@example.com", Membership.Role.SCANNER)

    response = _client_for(scanner).post(
        f"/api/organizations/{organization.id}/venues/", {"name": "New Hall"}
    )

    assert response.status_code == 403


@pytest.mark.django_db
def test_scanner_can_view_venue(organization: Organization, venue: Venue, owner: User) -> None:
    scanner = _add_member(organization, owner, "scanner@example.com", Membership.Role.SCANNER)

    response = _client_for(scanner).get(f"/api/organizations/{organization.id}/venues/{venue.id}/")

    assert response.status_code == 200


@pytest.mark.django_db
def test_scanner_cannot_import_layout(
    organization: Organization, venue: Venue, owner: User
) -> None:
    scanner = _add_member(organization, owner, "scanner@example.com", Membership.Role.SCANNER)

    response = _client_for(scanner).post(
        f"/api/organizations/{organization.id}/venues/{venue.id}/layout/",
        {"sections": [], "general_admission_zones": []},
        format="json",
    )

    assert response.status_code == 403


@pytest.mark.django_db
def test_owner_can_create_venue(organization: Organization, owner: User) -> None:
    response = _client_for(owner).post(
        f"/api/organizations/{organization.id}/venues/",
        {"name": "New Hall", "city": "Gdansk"},
    )

    assert response.status_code == 201
    assert response.data["name"] == "New Hall"


@pytest.mark.django_db
def test_member_can_list_seats_with_real_ids(
    organization: Organization, venue: Venue, owner: User
) -> None:
    import_venue_layout(
        venue=venue,
        sections=[
            {
                "name": "A",
                "rows": [
                    {
                        "name": "1",
                        "seats": [
                            {"label": "1", "x": 0.0, "y": 0.0, "seat_type": "standard"},
                        ],
                    },
                ],
            }
        ],
        general_admission_zones=[{"name": "Lawn", "capacity": 50}],
    )

    seats_response = _client_for(owner).get(
        f"/api/organizations/{organization.id}/venues/{venue.id}/seats/"
    )
    zones_response = _client_for(owner).get(
        f"/api/organizations/{organization.id}/venues/{venue.id}/zones/"
    )

    assert seats_response.status_code == 200
    assert seats_response.data[0]["label"] == "1"
    assert seats_response.data[0]["row_name"] == "1"
    assert seats_response.data[0]["section_name"] == "A"
    assert zones_response.status_code == 200
    assert zones_response.data[0]["name"] == "Lawn"


@pytest.mark.django_db
def test_seats_not_visible_to_outsider(
    organization: Organization, venue: Venue, outsider: User
) -> None:
    response = _client_for(outsider).get(
        f"/api/organizations/{organization.id}/venues/{venue.id}/seats/"
    )

    assert response.status_code == 404
