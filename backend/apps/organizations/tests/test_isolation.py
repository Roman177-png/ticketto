import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.organizations.models import Organization
from apps.organizations.services import create_organization


@pytest.fixture
def owner_a() -> User:
    return register_user(email="owner-a@example.com", password="a-strong-password-1")


@pytest.fixture
def org_a(owner_a: User) -> Organization:
    return create_organization(owner=owner_a, name="Org A")


@pytest.fixture
def outsider() -> User:
    return register_user(email="outsider@example.com", password="a-strong-password-1")


def _client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
def test_detail_of_other_organization_is_not_found(org_a: Organization, outsider: User) -> None:
    client = _client_for(outsider)

    response = client.get(f"/api/organizations/{org_a.id}/")

    assert response.status_code == 404


@pytest.mark.django_db
def test_members_of_other_organization_is_not_found(org_a: Organization, outsider: User) -> None:
    client = _client_for(outsider)

    response = client.get(f"/api/organizations/{org_a.id}/members/")

    assert response.status_code == 404


@pytest.mark.django_db
def test_cannot_invite_to_other_organization(org_a: Organization, outsider: User) -> None:
    client = _client_for(outsider)

    response = client.post(
        f"/api/organizations/{org_a.id}/invitations/",
        {"email": "new@example.com", "role": "scanner"},
    )

    assert response.status_code == 404


@pytest.mark.django_db
def test_list_only_returns_own_organizations(
    org_a: Organization, owner_a: User, outsider: User
) -> None:
    create_organization(owner=outsider, name="Org B")

    response = _client_for(owner_a).get("/api/organizations/")

    names = {item["name"] for item in response.data}
    assert names == {"Org A"}


@pytest.mark.django_db
def test_member_can_see_own_organization(org_a: Organization, owner_a: User) -> None:
    response = _client_for(owner_a).get(f"/api/organizations/{org_a.id}/")

    assert response.status_code == 200
    assert response.data["name"] == "Org A"
