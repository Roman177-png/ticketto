from django.db import models

from apps.accounts.models import User
from apps.common.models import BaseModel
from apps.organizations.models import Organization


class AuditLogEntry(BaseModel):
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE, related_name="audit_log_entries"
    )
    actor = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="audit_log_entries"
    )
    actor_email = models.EmailField()
    action = models.CharField(max_length=100)
    target_type = models.CharField(max_length=100, blank=True)
    target_id = models.CharField(max_length=100, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["organization", "-created_at"], name="audit_log_org_created_idx"),
        ]
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.action} by {self.actor_email} in {self.organization_id}"
