from django.db import models

from apps.accounts.models import User
from apps.common.models import BaseModel
from apps.events.models import Event, TicketType
from apps.venues.models import Seat


class SeatHold(BaseModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        RELEASED = "released", "Released"
        EXPIRED = "expired", "Expired"

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="seat_holds")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="seat_holds")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    expires_at = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(fields=["event", "status", "expires_at"], name="seat_hold_sweep_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.event_id} / {self.user_id} / {self.status}"


class EventSeat(BaseModel):
    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        HELD = "held", "Held"
        SOLD = "sold", "Sold"
        BLOCKED = "blocked", "Blocked"

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="event_seats")
    seat = models.ForeignKey(Seat, on_delete=models.CASCADE, related_name="event_seats")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    hold = models.ForeignKey(
        SeatHold, on_delete=models.SET_NULL, null=True, blank=True, related_name="seats"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["event", "seat"], name="unique_event_seat"),
        ]

    def __str__(self) -> str:
        return f"{self.event_id} / {self.seat_id}"


class GeneralAdmissionHold(BaseModel):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        RELEASED = "released", "Released"
        EXPIRED = "expired", "Expired"

    event = models.ForeignKey(
        Event, on_delete=models.CASCADE, related_name="general_admission_holds"
    )
    ticket_type = models.ForeignKey(TicketType, on_delete=models.CASCADE, related_name="holds")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="general_admission_holds")
    quantity = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    expires_at = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(fields=["event", "status", "expires_at"], name="ga_hold_sweep_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0), name="ga_hold_quantity_positive"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.event_id} / {self.user_id} / {self.status}"
