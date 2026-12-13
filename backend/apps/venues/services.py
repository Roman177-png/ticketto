from dataclasses import dataclass

from django.db import transaction

from apps.organizations.models import Organization
from apps.venues.models import GeneralAdmissionZone, Row, Seat, Section, Venue


@dataclass(frozen=True, slots=True)
class VenueLayoutSummary:
    sections: int
    rows: int
    seats: int
    general_admission_zones: int


def create_venue(
    *, organization: Organization, name: str, city: str = "", address: str = ""
) -> Venue:
    return Venue.objects.create(organization=organization, name=name, city=city, address=address)


@transaction.atomic
def import_venue_layout(
    *, venue: Venue, sections: list[dict], general_admission_zones: list[dict]
) -> VenueLayoutSummary:
    # Import replaces the venue's whole layout rather than diffing it, which keeps this
    # a single predictable operation instead of a merge with its own edge cases.
    venue.sections.all().delete()
    venue.general_admission_zones.all().delete()

    row_count = 0
    seats_to_create: list[Seat] = []
    for section_data in sections:
        section = Section.objects.create(venue=venue, name=section_data["name"])
        for row_data in section_data["rows"]:
            row = Row.objects.create(section=section, name=row_data["name"])
            row_count += 1
            seats_to_create.extend(
                Seat(
                    row=row,
                    label=seat_data["label"],
                    x=seat_data["x"],
                    y=seat_data["y"],
                    seat_type=seat_data["seat_type"],
                )
                for seat_data in row_data["seats"]
            )
    Seat.objects.bulk_create(seats_to_create)

    zones = GeneralAdmissionZone.objects.bulk_create(
        GeneralAdmissionZone(venue=venue, name=zone["name"], capacity=zone["capacity"])
        for zone in general_admission_zones
    )

    return VenueLayoutSummary(
        sections=len(sections),
        rows=row_count,
        seats=len(seats_to_create),
        general_admission_zones=len(zones),
    )
