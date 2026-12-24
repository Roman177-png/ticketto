import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class SeatStatus:
    seat_id: uuid.UUID
    status: str


@dataclass(frozen=True)
class EventSeatsChanged:
    event_id: uuid.UUID
    seats: list[SeatStatus]
