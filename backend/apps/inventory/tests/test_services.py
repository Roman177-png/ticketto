import time

import pytest

from apps.events.models import Event
from apps.inventory.models import EventSeat, EventZoneInventory
from apps.inventory.services import generate_event_inventory
from apps.organizations.models import Organization
from apps.venues.models import Venue
from apps.venues.services import create_venue, import_venue_layout


@pytest.mark.django_db
def test_generate_inventory_creates_seats_and_zones(event: Event) -> None:
    summary = generate_event_inventory(event=event)

    assert summary.seats == 2
    assert summary.zones == 1
    assert EventSeat.objects.filter(event=event).count() == 2
    zone_inventory = EventZoneInventory.objects.get(event=event)
    assert zone_inventory.capacity == 100
    assert zone_inventory.sold == 0


@pytest.mark.django_db
def test_generate_inventory_defaults_seats_to_available(event: Event) -> None:
    generate_event_inventory(event=event)

    statuses = set(EventSeat.objects.filter(event=event).values_list("status", flat=True))
    assert statuses == {EventSeat.Status.AVAILABLE}


@pytest.mark.django_db
def test_generate_inventory_is_idempotent(event: Event) -> None:
    generate_event_inventory(event=event)
    summary = generate_event_inventory(event=event)

    assert summary.seats == 2
    assert EventSeat.objects.filter(event=event).count() == 2


@pytest.mark.django_db
def test_generate_inventory_for_5000_seats_is_fast(
    event: Event, organization: Organization
) -> None:
    big_venue: Venue = create_venue(organization=organization, name="Arena")
    rows = [
        {
            "name": str(row_index),
            "seats": [
                {
                    "label": str(seat_index),
                    "x": float(seat_index),
                    "y": 0.0,
                    "seat_type": "standard",
                }
                for seat_index in range(50)
            ],
        }
        for row_index in range(100)
    ]
    import_venue_layout(
        venue=big_venue, sections=[{"name": "Main", "rows": rows}], general_admission_zones=[]
    )
    event.venue = big_venue
    event.save(update_fields=["venue"])

    started_at = time.monotonic()
    summary = generate_event_inventory(event=event)
    elapsed = time.monotonic() - started_at

    assert summary.seats == 5000
    assert elapsed < 3.0
