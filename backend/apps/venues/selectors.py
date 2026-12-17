import uuid

from django.db.models import QuerySet

from apps.common.exceptions import NotFoundError
from apps.organizations.models import Organization
from apps.venues.models import GeneralAdmissionZone, Seat, Venue


def list_venues_for_organization(*, organization: Organization) -> QuerySet[Venue]:
    return Venue.objects.filter(organization=organization).order_by("name")


def get_venue_for_organization(*, organization: Organization, venue_id: uuid.UUID | str) -> Venue:
    venue = Venue.objects.filter(organization=organization, id=venue_id).first()
    if venue is None:
        raise NotFoundError("Venue not found.")
    return venue


def get_venue_layout(*, venue: Venue) -> dict:
    sections = venue.sections.order_by("name").prefetch_related("rows__seats").all()
    return {
        "sections": [
            {
                "name": section.name,
                "rows": [
                    {
                        "name": row.name,
                        "seats": [
                            {
                                "label": seat.label,
                                "x": seat.x,
                                "y": seat.y,
                                "seat_type": seat.seat_type,
                            }
                            for seat in sorted(row.seats.all(), key=lambda s: s.label)
                        ],
                    }
                    for row in sorted(section.rows.all(), key=lambda r: r.name)
                ],
            }
            for section in sections
        ],
        "general_admission_zones": [
            {"name": zone.name, "capacity": zone.capacity}
            for zone in venue.general_admission_zones.order_by("name")
        ],
    }


def list_seats_for_venue(*, venue: Venue) -> QuerySet[Seat]:
    return Seat.objects.filter(row__section__venue=venue).select_related("row__section")


def list_general_admission_zones_for_venue(*, venue: Venue) -> QuerySet[GeneralAdmissionZone]:
    return GeneralAdmissionZone.objects.filter(venue=venue)


def get_seats_by_ids(*, venue: Venue, seat_ids: list[uuid.UUID]) -> list[Seat]:
    seats = list(
        Seat.objects.filter(id__in=seat_ids, row__section__venue=venue).select_related(
            "row__section"
        )
    )
    if len(seats) != len(set(seat_ids)):
        raise NotFoundError("One or more seats were not found in this venue.")
    return seats


def get_zones_by_ids(*, venue: Venue, zone_ids: list[uuid.UUID]) -> list[GeneralAdmissionZone]:
    zones = list(GeneralAdmissionZone.objects.filter(id__in=zone_ids, venue=venue))
    if len(zones) != len(set(zone_ids)):
        raise NotFoundError("One or more zones were not found in this venue.")
    return zones
