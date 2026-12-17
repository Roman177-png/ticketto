import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.organizations.models import Invitation, Membership, Organization
from apps.organizations.selectors import get_membership_for_user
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
def test_owner_can_change_member_role(organization: Organization, owner: User) -> None:
    scanner = _add_member(organization, owner, "scanner@example.com", Membership.Role.SCANNER)
    membership = get_membership_for_user(organization=organization, user=scanner)
    assert membership is not None

    response = _client_for(owner).patch(
        f"/api/organizations/{organization.id}/members/{membership.id}/",
        {"role": Membership.Role.MANAGER},
    )

    assert response.status_code == 200
    assert response.data["role"] == Membership.Role.MANAGER


@pytest.mark.django_db
def test_scanner_cannot_change_member_role(organization: Organization, owner: User) -> None:
    scanner = _add_member(organization, owner, "scanner@example.com", Membership.Role.SCANNER)
    membership = get_membership_for_user(organization=organization, user=scanner)
    assert membership is not None

    response = _client_for(scanner).patch(
        f"/api/organizations/{organization.id}/members/{membership.id}/",
        {"role": Membership.Role.MANAGER},
    )

    assert response.status_code == 403


@pytest.mark.django_db
def test_cannot_demote_sole_owner(organization: Organization, owner: User) -> None:
    membership = get_membership_for_user(organization=organization, user=owner)
    assert membership is not None

    response = _client_for(owner).patch(
        f"/api/organizations/{organization.id}/members/{membership.id}/",
        {"role": Membership.Role.MANAGER},
    )

    assert response.status_code == 409


@pytest.mark.django_db
def test_owner_can_remove_member(organization: Organization, owner: User) -> None:
    scanner = _add_member(organization, owner, "scanner@example.com", Membership.Role.SCANNER)
    membership = get_membership_for_user(organization=organization, user=scanner)
    assert membership is not None

    response = _client_for(owner).delete(
        f"/api/organizations/{organization.id}/members/{membership.id}/"
    )

    assert response.status_code == 204
    assert get_membership_for_user(organization=organization, user=scanner) is None


@pytest.mark.django_db
def test_cannot_remove_sole_owner(organization: Organization, owner: User) -> None:
    membership = get_membership_for_user(organization=organization, user=owner)
    assert membership is not None

    response = _client_for(owner).delete(
        f"/api/organizations/{organization.id}/members/{membership.id}/"
    )

    assert response.status_code == 409


@pytest.mark.django_db
def test_owner_can_list_pending_invitations(organization: Organization, owner: User) -> None:
    invite_member(
        organization=organization,
        email="new@example.com",
        role=Membership.Role.SCANNER,
        invited_by=owner,
    )

    response = _client_for(owner).get(f"/api/organizations/{organization.id}/invitations/")

    assert response.status_code == 200
    assert response.data["count"] == 1


@pytest.mark.django_db
def test_owner_can_revoke_invitation(organization: Organization, owner: User) -> None:
    invitation = invite_member(
        organization=organization,
        email="new@example.com",
        role=Membership.Role.SCANNER,
        invited_by=owner,
    )

    response = _client_for(owner).delete(
        f"/api/organizations/{organization.id}/invitations/{invitation.id}/"
    )

    assert response.status_code == 204
    assert not Invitation.objects.filter(id=invitation.id).exists()


@pytest.mark.django_db
def test_cannot_revoke_accepted_invitation(organization: Organization, owner: User) -> None:
    scanner_email = "scanner@example.com"
    invitation = invite_member(
        organization=organization,
        email=scanner_email,
        role=Membership.Role.SCANNER,
        invited_by=owner,
    )
    user = register_user(email=scanner_email, password="a-strong-password-1")
    accept_invitation(token=invitation.token, user=user)

    response = _client_for(owner).delete(
        f"/api/organizations/{organization.id}/invitations/{invitation.id}/"
    )

    assert response.status_code == 409
