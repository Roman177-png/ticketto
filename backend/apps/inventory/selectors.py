from django.db.models import QuerySet

from apps.events.models import Event
from apps.inventory.models import EventSeat, EventZoneInventory


def list_event_seats(*, event: Event) -> QuerySet[EventSeat]:
    return EventSeat.objects.filter(event=event)


def list_event_zone_inventories(*, event: Event) -> QuerySet[EventZoneInventory]:
    return EventZoneInventory.objects.filter(event=event)


def get_inventory_summary(*, event: Event) -> dict[str, int]:
    seats = list_event_seats(event=event)
    zones = list(list_event_zone_inventories(event=event))
    return {
        "seats_total": seats.count(),
        "seats_available": seats.filter(status=EventSeat.Status.AVAILABLE).count(),
        "zones_total": len(zones),
        "zone_capacity_total": sum(zone.capacity for zone in zones),
        "zone_sold_total": sum(zone.sold for zone in zones),
    }
