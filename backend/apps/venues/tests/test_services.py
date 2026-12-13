import pytest
from django.db import IntegrityError

from apps.organizations.models import Organization
from apps.venues.models import GeneralAdmissionZone, Row, Seat, Section, Venue
from apps.venues.services import create_venue, import_venue_layout


@pytest.mark.django_db
def test_create_venue(organization: Organization) -> None:
    venue = create_venue(organization=organization, name="Arena", city="Krakow")

    assert venue.organization_id == organization.id
    assert venue.city == "Krakow"


@pytest.mark.django_db
def test_import_layout_creates_sections_rows_seats(venue: Venue) -> None:
    summary = import_venue_layout(
        venue=venue,
        sections=[
            {
                "name": "A",
                "rows": [
                    {
                        "name": "1",
                        "seats": [
                            {"label": "1", "x": 0.0, "y": 0.0, "seat_type": "standard"},
                            {"label": "2", "x": 1.0, "y": 0.0, "seat_type": "accessible"},
                        ],
                    }
                ],
            }
        ],
        general_admission_zones=[{"name": "Lawn", "capacity": 500}],
    )

    assert summary.sections == 1
    assert summary.rows == 1
    assert summary.seats == 2
    assert summary.general_admission_zones == 1
    assert Section.objects.filter(venue=venue).count() == 1
    assert Row.objects.count() == 1
    assert Seat.objects.count() == 2
    assert GeneralAdmissionZone.objects.filter(venue=venue, capacity=500).exists()


@pytest.mark.django_db
def test_import_layout_replaces_existing_layout(venue: Venue) -> None:
    import_venue_layout(
        venue=venue,
        sections=[
            {
                "name": "A",
                "rows": [
                    {
                        "name": "1",
                        "seats": [{"label": "1", "x": 0.0, "y": 0.0, "seat_type": "standard"}],
                    }
                ],
            }
        ],
        general_admission_zones=[],
    )

    summary = import_venue_layout(
        venue=venue,
        sections=[
            {
                "name": "B",
                "rows": [
                    {
                        "name": "1",
                        "seats": [{"label": "1", "x": 0.0, "y": 0.0, "seat_type": "standard"}],
                    }
                ],
            }
        ],
        general_admission_zones=[],
    )

    assert summary.sections == 1
    assert Section.objects.filter(venue=venue).count() == 1
    assert Section.objects.get(venue=venue).name == "B"


@pytest.mark.django_db
def test_import_layout_uses_bulk_create_for_5000_seats(venue: Venue) -> None:
    import time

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

    started_at = time.monotonic()
    summary = import_venue_layout(
        venue=venue,
        sections=[{"name": "Main", "rows": rows}],
        general_admission_zones=[],
    )
    elapsed = time.monotonic() - started_at

    assert summary.seats == 5000
    assert elapsed < 3.0


@pytest.mark.django_db
def test_seat_label_must_be_unique_within_row(venue: Venue) -> None:
    section = Section.objects.create(venue=venue, name="A")
    row = Row.objects.create(section=section, name="1")
    Seat.objects.create(row=row, label="1", x=0.0, y=0.0)

    with pytest.raises(IntegrityError):
        Seat.objects.create(row=row, label="1", x=1.0, y=0.0)


@pytest.mark.django_db
def test_general_admission_zone_capacity_must_be_positive(venue: Venue) -> None:
    with pytest.raises(IntegrityError):
        GeneralAdmissionZone.objects.create(venue=venue, name="Lawn", capacity=0)
