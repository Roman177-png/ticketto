import uuid
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class WaitingRoomAdvanced:
    """Someone was admitted or the queue shifted for this event — tells connected
    clients to re-check their own position rather than broadcasting everyone's."""

    event_id: uuid.UUID
