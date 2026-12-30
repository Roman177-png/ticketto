import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class EventCatalogChanged:
    """Raised whenever a change could affect what the public catalog shows for an event."""

    event_id: uuid.UUID


@dataclass(frozen=True)
class EventCancelled:
    """Raised once an event moves to CANCELLED, to trigger mass refunds elsewhere."""

    event_id: uuid.UUID
