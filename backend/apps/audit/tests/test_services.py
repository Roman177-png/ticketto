import pytest

from apps.accounts.models import User
from apps.audit.models import AuditLogEntry
from apps.audit.selectors import list_audit_log_for_organization
from apps.audit.services import record_action
from apps.organizations.models import Organization


@pytest.mark.django_db
def test_record_action_creates_an_entry(organization: Organization, owner: User) -> None:
    entry = record_action(
        organization=organization,
        actor=owner,
        action="event.transitioned",
        target_type="event",
        target_id="abc",
        metadata={"to_status": "published"},
    )

    assert AuditLogEntry.objects.get(id=entry.id).actor_email == owner.email
    assert entry.metadata == {"to_status": "published"}


@pytest.mark.django_db
def test_list_audit_log_is_scoped_to_organization(
    organization: Organization, owner: User
) -> None:
    other_organization = Organization.objects.create(name="Other", slug="other")
    record_action(organization=organization, actor=owner, action="member.invited")
    record_action(organization=other_organization, actor=owner, action="member.invited")

    entries = list_audit_log_for_organization(organization=organization)

    assert entries.count() == 1
