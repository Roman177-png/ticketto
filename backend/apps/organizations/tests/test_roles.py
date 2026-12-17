import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.organizations.models import Membership, Organization
from apps.organizations.services import accept_invitation, create_organization, invite_member


@pytest.fixture
def owner() -> User:
    return register_user(email="owner@example.com", password="a-strong-password-1")


@pytest.fixture
def organization(owner: User) -> Organization:
    return create_organization(owner=owner, name="Acme Events")


def _add_member(organization: Organization, owner: User, email: str, role: str) -> User:
    invitation = invite_member(organization=organization, email=email, role=role, invited_by=owner)
    user = register_user(email=email, password="a-strong-password-1")
    accept_invitation(token=invitation.token, user=user)
    return user


def _client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
def test_owner_can_invite(organization: Organization, owner: User) -> None:
    response = _client_for(owner).post(
        f"/api/organizations/{organization.id}/invitations/",
        {"email": "new@example.com", "role": Membership.Role.MANAGER},
    )

    assert response.status_code == 201


@pytest.mark.django_db
def test_manager_can_invite(organization: Organization, owner: User) -> None:
    manager = _add_member(organization, owner, "manager@example.com", Membership.Role.MANAGER)

    response = _client_for(manager).post(
        f"/api/organizations/{organization.id}/invitations/",
        {"email": "new@example.com", "role": Membership.Role.SCANNER},
    )

    assert response.status_code == 201


@pytest.mark.django_db
def test_scanner_cannot_invite(organization: Organization, owner: User) -> None:
    scanner = _add_member(organization, owner, "scanner@example.com", Membership.Role.SCANNER)

    response = _client_for(scanner).post(
        f"/api/organizations/{organization.id}/invitations/",
        {"email": "new@example.com", "role": Membership.Role.SCANNER},
    )

    assert response.status_code == 403


@pytest.mark.django_db
def test_scanner_can_still_view_members(organization: Organization, owner: User) -> None:
    scanner = _add_member(organization, owner, "scanner@example.com", Membership.Role.SCANNER)

    response = _client_for(scanner).get(f"/api/organizations/{organization.id}/members/")

    assert response.status_code == 200
    assert response.data["count"] == 2
