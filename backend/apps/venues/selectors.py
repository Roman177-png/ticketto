import uuid

from django.db.models import QuerySet

from apps.common.exceptions import NotFoundError
from apps.organizations.models import Organization
from apps.venues.models import Venue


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
