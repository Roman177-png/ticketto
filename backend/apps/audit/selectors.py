from django.db.models import QuerySet

from apps.audit.models import AuditLogEntry
from apps.organizations.models import Organization


def list_audit_log_for_organization(*, organization: Organization) -> QuerySet[AuditLogEntry]:
    return AuditLogEntry.objects.filter(organization=organization).select_related("actor")
