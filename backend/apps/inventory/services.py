from dataclasses import dataclass

from django.db import transaction

from apps.events.models import Event
from apps.inventory.models import EventSeat, EventZoneInventory
from apps.venues.selectors import list_general_admission_zones_for_venue, list_seats_for_venue


@dataclass(frozen=True, slots=True)
class EventInventorySummary:
    seats: int
    zones: int


@transaction.atomic
def generate_event_inventory(*, event: Event) -> EventInventorySummary:
    # Regenerating is a full replace, same as the venue layout import (ADR 0005):
    # the venue layout hasn't sold anything yet at this point in the event lifecycle,
    # so there is nothing to merge against.
    EventSeat.objects.filter(event=event).delete()
    EventZoneInventory.objects.filter(event=event).delete()

    seats = list(list_seats_for_venue(venue=event.venue))
    zones = list(list_general_admission_zones_for_venue(venue=event.venue))

    EventSeat.objects.bulk_create(EventSeat(event=event, seat=seat) for seat in seats)
    EventZoneInventory.objects.bulk_create(
        EventZoneInventory(event=event, zone=zone, capacity=zone.capacity) for zone in zones
    )

    return EventInventorySummary(seats=len(seats), zones=len(zones))
