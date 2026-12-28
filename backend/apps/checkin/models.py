from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.common.models import BaseModel
from apps.events.models import Event
from apps.tickets.models import Ticket


class CheckIn(BaseModel):
    class Result(models.TextChoices):
        ACCEPTED = "accepted", "Accepted"
        DUPLICATE = "duplicate", "Duplicate"
        INVALID = "invalid", "Invalid"

    event = models.ForeignKey(Event, on_delete=models.PROTECT, related_name="check_ins")
    ticket = models.ForeignKey(
        Ticket, on_delete=models.PROTECT, related_name="check_ins", null=True, blank=True
    )
    scanned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="check_ins"
    )
    device_id = models.CharField(max_length=64)
    client_scan_id = models.UUIDField(unique=True)
    scanned_at = models.DateTimeField()
    result = models.CharField(max_length=20, choices=Result.choices)
    reason = models.CharField(max_length=40, blank=True, default="")

    class Meta:
        indexes = [models.Index(fields=["event", "ticket"], name="checkin_event_ticket_idx")]
        constraints = [
            models.UniqueConstraint(
                fields=["ticket"],
                condition=Q(result="accepted"),
                name="unique_accepted_checkin_per_ticket",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.ticket_id} @ {self.event_id} ({self.result})"
