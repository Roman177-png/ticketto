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


def list_members(*, organization: Organization) -> QuerySet[Membership]:
    return (
        Membership.objects.filter(organization=organization)
        .select_related("user")
        .order_by("role", "user__email")
    )


def get_invitation_by_token(*, token: str) -> Invitation | None:
    return Invitation.objects.filter(token=token).select_related("organization").first()
