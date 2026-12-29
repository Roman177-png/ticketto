from django.db import models

from apps.common.models import BaseModel
from apps.events.models import Event


class WaitingRoomConfig(BaseModel):
    event = models.OneToOneField(Event, on_delete=models.CASCADE, related_name="waiting_room")
    enabled = models.BooleanField(default=False)
    admit_rate_per_minute = models.PositiveIntegerField(default=60)

    def __str__(self) -> str:
        return f"waiting room for {self.event_id}"
