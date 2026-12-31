import uuid

from django.db.models import QuerySet

from apps.accounts.models import User
from apps.common.exceptions import NotFoundError
from apps.organizations.models import Invitation, Membership, Organization


def list_organizations_for_user(*, user: User) -> QuerySet[Organization]:
    return Organization.objects.filter(memberships__user=user).distinct().order_by("name")


def get_organization_for_user(*, organization_id: uuid.UUID | str, user: User) -> Organization:
    organization = Organization.objects.filter(id=organization_id, memberships__user=user).first()
    if organization is None:
        raise NotFoundError("Organization not found.")
    return organization


def get_membership_for_user(*, organization: Organization, user: User) -> Membership | None:
    return Membership.objects.filter(organization=organization, user=user).first()


MEMBER_ORDERING_FIELDS = ("role", "user__email", "created_at")


def list_members(
    *, organization: Organization, role: str | None = None, ordering: str = "role"
) -> QuerySet[Membership]:
    members = Membership.objects.filter(organization=organization).select_related("user")
    if role:
        members = members.filter(role=role)
    return members.order_by(ordering, "user__email")


def get_member_by_id(*, organization: Organization, membership_id: uuid.UUID | str) -> Membership:
    membership = (
        Membership.objects.filter(organization=organization, id=membership_id)
        .select_related("user")
        .first()
    )
    if membership is None:
        raise NotFoundError("Member not found.")
    return membership


def list_invitations_for_organization(*, organization: Organization) -> QuerySet[Invitation]:
    return Invitation.objects.filter(organization=organization).order_by("-created_at")


def get_invitation_for_organization(
    *, organization: Organization, invitation_id: uuid.UUID | str
) -> Invitation:
    invitation = Invitation.objects.filter(organization=organization, id=invitation_id).first()
    if invitation is None:
        raise NotFoundError("Invitation not found.")
    return invitation


def get_invitation_by_token(*, token: str) -> Invitation | None:
    return Invitation.objects.filter(token=token).select_related("organization").first()


def get_organization_by_stripe_account_id(*, stripe_account_id: str) -> Organization | None:
    return Organization.objects.filter(stripe_account_id=stripe_account_id).first()
