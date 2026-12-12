from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.common.exceptions import ConflictError, ValidationError
from apps.organizations.models import Membership
from apps.organizations.selectors import (
    get_membership_for_user,
    list_members,
    list_organizations_for_user,
)
from apps.organizations.services import accept_invitation, create_organization, invite_member


@pytest.fixture
def owner() -> User:
    return register_user(email="owner@example.com", password="a-strong-password-1")


@pytest.mark.django_db
def test_create_organization_makes_owner_a_member(owner: User) -> None:
    organization = create_organization(owner=owner, name="Acme Events")

    membership = get_membership_for_user(organization=organization, user=owner)
    assert membership is not None
    assert membership.role == Membership.Role.OWNER
    assert organization.slug == "acme-events"


@pytest.mark.django_db
def test_create_organization_generates_unique_slug_on_collision(owner: User) -> None:
    create_organization(owner=owner, name="Acme Events")
    second_owner = register_user(email="owner2@example.com", password="a-strong-password-1")

    second = create_organization(owner=second_owner, name="Acme Events")

    assert second.slug == "acme-events-2"


@pytest.mark.django_db
def test_list_organizations_for_user_excludes_other_orgs(owner: User) -> None:
    mine = create_organization(owner=owner, name="Mine")
    other_owner = register_user(email="other@example.com", password="a-strong-password-1")
    create_organization(owner=other_owner, name="Theirs")

    visible = list(list_organizations_for_user(user=owner))

    assert visible == [mine]


@pytest.mark.django_db
def test_invite_member_rejects_unknown_role(owner: User) -> None:
    organization = create_organization(owner=owner, name="Acme Events")

    with pytest.raises(ValidationError):
        invite_member(
            organization=organization, email="x@example.com", role="admin", invited_by=owner
        )


@pytest.mark.django_db
def test_invite_member_rejects_existing_member(owner: User) -> None:
    organization = create_organization(owner=owner, name="Acme Events")

    with pytest.raises(ConflictError):
        invite_member(
            organization=organization,
            email=owner.email,
            role=Membership.Role.MANAGER,
            invited_by=owner,
        )


@pytest.mark.django_db
def test_accept_invitation_creates_membership(owner: User) -> None:
    organization = create_organization(owner=owner, name="Acme Events")
    invitation = invite_member(
        organization=organization,
        email="new@example.com",
        role=Membership.Role.SCANNER,
        invited_by=owner,
    )
    new_user = register_user(email="new@example.com", password="a-strong-password-1")

    membership = accept_invitation(token=invitation.token, user=new_user)

    assert membership.role == Membership.Role.SCANNER
    assert {m.user for m in list_members(organization=organization)} == {owner, new_user}


@pytest.mark.django_db
def test_accept_invitation_rejects_wrong_email(owner: User) -> None:
    organization = create_organization(owner=owner, name="Acme Events")
    invitation = invite_member(
        organization=organization,
        email="new@example.com",
        role=Membership.Role.SCANNER,
        invited_by=owner,
    )
    someone_else = register_user(email="someone-else@example.com", password="a-strong-password-1")

    with pytest.raises(ValidationError):
        accept_invitation(token=invitation.token, user=someone_else)


@pytest.mark.django_db
def test_accept_invitation_rejects_expired_token(owner: User) -> None:
    organization = create_organization(owner=owner, name="Acme Events")
    invitation = invite_member(
        organization=organization,
        email="new@example.com",
        role=Membership.Role.SCANNER,
        invited_by=owner,
    )
    invitation.expires_at = timezone.now() - timedelta(seconds=1)
    invitation.save(update_fields=["expires_at"])
    new_user = register_user(email="new@example.com", password="a-strong-password-1")

    with pytest.raises(ValidationError):
        accept_invitation(token=invitation.token, user=new_user)


@pytest.mark.django_db
def test_accept_invitation_rejects_already_accepted_token(owner: User) -> None:
    organization = create_organization(owner=owner, name="Acme Events")
    invitation = invite_member(
        organization=organization,
        email="new@example.com",
        role=Membership.Role.SCANNER,
        invited_by=owner,
    )
    new_user = register_user(email="new@example.com", password="a-strong-password-1")
    accept_invitation(token=invitation.token, user=new_user)

    other_user = register_user(email="other-new@example.com", password="a-strong-password-1")
    invitation.email = other_user.email
    invitation.save(update_fields=["email"])

    with pytest.raises(ValidationError):
        accept_invitation(token=invitation.token, user=other_user)
