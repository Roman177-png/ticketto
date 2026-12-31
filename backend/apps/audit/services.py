from apps.accounts.models import User
from apps.audit.models import AuditLogEntry
from apps.organizations.models import Organization


def record_action(
    *,
    organization: Organization,
    actor: User,
    action: str,
    target_type: str = "",
    target_id: str = "",
    metadata: dict | None = None,
) -> AuditLogEntry:
    return AuditLogEntry.objects.create(
        organization=organization,
        actor=actor,
        actor_email=actor.email,
        action=action,
        target_type=target_type,
        target_id=target_id,
        metadata=metadata or {},
    )
