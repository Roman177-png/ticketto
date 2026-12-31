import secrets
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from apps.accounts.models import User
from apps.common.exceptions import ConflictError, PermissionDeniedError, ValidationError
from apps.organizations.models import Invitation, Membership, Organization
from apps.organizations.selectors import (
    get_invitation_by_token,
    get_invitation_for_organization,
    get_member_by_id,
    get_membership_for_user,
)
from apps.organizations.tasks import send_invitation_email
from apps.payments.gateway import Balance, get_payment_gateway

INVITATION_LIFETIME = timedelta(days=7)
MANAGING_ROLES = (Membership.Role.OWNER, Membership.Role.MANAGER)


def require_managing_role(*, organization: Organization, user: User) -> Membership:
    membership = get_membership_for_user(organization=organization, user=user)
    if membership is None or membership.role not in MANAGING_ROLES:
        raise PermissionDeniedError("Only owners and managers can perform this action.")
    return membership


def _generate_unique_slug(name: str) -> str:
    base_slug = slugify(name)[:200] or "organization"
    slug = base_slug
    suffix = 1
    while Organization.objects.filter(slug=slug).exists():
        suffix += 1
        slug = f"{base_slug}-{suffix}"
    return slug


@transaction.atomic
def create_organization(*, owner: User, name: str) -> Organization:
    organization = Organization.objects.create(name=name, slug=_generate_unique_slug(name))
    Membership.objects.create(organization=organization, user=owner, role=Membership.Role.OWNER)
    return organization


@transaction.atomic
def invite_member(
    *, organization: Organization, email: str, role: str, invited_by: User
) -> Invitation:
    if role not in Membership.Role.values:
        raise ValidationError(f"Unknown role {role!r}.")

    if Membership.objects.filter(organization=organization, user__email__iexact=email).exists():
        raise ConflictError("This user is already a member of the organization.")

    invitation = Invitation.objects.create(
        organization=organization,
        email=email,
        role=role,
        invited_by=invited_by,
        token=secrets.token_urlsafe(32),
        expires_at=timezone.now() + INVITATION_LIFETIME,
    )
    transaction.on_commit(lambda: send_invitation_email.delay(str(invitation.id)))
    return invitation


@transaction.atomic
def accept_invitation(*, token: str, user: User) -> Membership:
    invitation = get_invitation_by_token(token=token)
    if invitation is None or not invitation.is_pending():
        raise ValidationError("This invitation is invalid or has expired.")

    if invitation.email.lower() != user.email.lower():
        raise ValidationError("This invitation was sent to a different email address.")

    if get_membership_for_user(organization=invitation.organization, user=user) is not None:
        raise ConflictError("You are already a member of this organization.")

    membership = Membership.objects.create(
        organization=invitation.organization, user=user, role=invitation.role
    )
    invitation.accepted_at = timezone.now()
    invitation.save(update_fields=["accepted_at"])
    return membership


def _is_sole_owner(*, membership: Membership) -> bool:
    if membership.role != Membership.Role.OWNER:
        return False
    other_owners = Membership.objects.filter(
        organization=membership.organization, role=Membership.Role.OWNER
    ).exclude(id=membership.id)
    return not other_owners.exists()


@transaction.atomic
def update_member_role(
    *, organization: Organization, actor: User, membership_id: str, role: str
) -> Membership:
    require_managing_role(organization=organization, user=actor)
    if role not in Membership.Role.values:
        raise ValidationError(f"Unknown role {role!r}.")

    membership = get_member_by_id(organization=organization, membership_id=membership_id)
    if membership.role == Membership.Role.OWNER and role != Membership.Role.OWNER:
        if _is_sole_owner(membership=membership):
            raise ConflictError("An organization must keep at least one owner.")

    membership.role = role
    membership.save(update_fields=["role"])
    return membership


@transaction.atomic
def remove_member(*, organization: Organization, actor: User, membership_id: str) -> None:
    require_managing_role(organization=organization, user=actor)
    membership = get_member_by_id(organization=organization, membership_id=membership_id)
    if _is_sole_owner(membership=membership):
        raise ConflictError("An organization must keep at least one owner.")
    membership.delete()


@transaction.atomic
def revoke_invitation(*, organization: Organization, actor: User, invitation_id: str) -> None:
    require_managing_role(organization=organization, user=actor)
    invitation = get_invitation_for_organization(
        organization=organization, invitation_id=invitation_id
    )
    if invitation.accepted_at is not None:
        raise ConflictError("This invitation was already accepted.")
    invitation.delete()


def start_connect_onboarding(
    *, organization: Organization, user: User, return_url: str, refresh_url: str
) -> str:
    require_managing_role(organization=organization, user=user)
    gateway = get_payment_gateway()

    if not organization.stripe_account_id:
        account_id = gateway.create_connect_account(organization=organization)
        organization.stripe_account_id = account_id
        organization.save(update_fields=["stripe_account_id"])

    return gateway.create_account_link(
        stripe_account_id=organization.stripe_account_id,
        return_url=return_url,
        refresh_url=refresh_url,
    )


def sync_connect_status(*, organization: Organization) -> Organization:
    if not organization.stripe_account_id:
        return organization

    status = get_payment_gateway().get_account_status(
        stripe_account_id=organization.stripe_account_id
    )
    organization.charges_enabled = status.charges_enabled
    organization.payouts_enabled = status.payouts_enabled
    organization.save(update_fields=["charges_enabled", "payouts_enabled"])
    return organization


def get_connect_balance(*, organization: Organization, user: User) -> Balance:
    require_managing_role(organization=organization, user=user)
    if not organization.stripe_account_id:
        raise ConflictError("Connect a payment account for this organization first.")
    return get_payment_gateway().get_balance(stripe_account_id=organization.stripe_account_id)
