import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class EventCatalogChanged:
    """Raised whenever a change could affect what the public catalog shows for an event."""

    event_id: uuid.UUID
