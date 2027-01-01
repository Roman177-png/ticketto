from django.db import models

from apps.accounts.models import User
from apps.common.models import BaseModel
from apps.events.models import Event
from apps.orders.models import Order, OrderItem
from apps.venues.models import Seat


class Ticket(BaseModel):
    class Status(models.TextChoices):
        VALID = "valid", "Valid"
        REVOKED = "revoked", "Revoked"

    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="tickets")
    order_item = models.OneToOneField(OrderItem, on_delete=models.PROTECT, related_name="ticket")
    event = models.ForeignKey(Event, on_delete=models.PROTECT, related_name="tickets")
    seat = models.ForeignKey(
        Seat, on_delete=models.PROTECT, null=True, blank=True, related_name="tickets"
    )
    owner = models.ForeignKey(User, on_delete=models.PROTECT, related_name="tickets")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.VALID)
    # Bumped on reissue (a transfer, a later day) so a QR code printed before that
    # point stops verifying even though its signature is still cryptographically valid.
    version = models.PositiveIntegerField(default=1)
    pdf_path = models.CharField(max_length=255, blank=True, default="")
    pdf_generated_at = models.DateTimeField(null=True, blank=True)
    emailed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["owner"], name="ticket_owner_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.id} / {self.status}"
