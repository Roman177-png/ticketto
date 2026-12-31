from datetime import datetime

from django.conf import settings
from django.db import transaction

from apps.common.events import dispatch
from apps.common.exceptions import ConflictError, ValidationError
from apps.common.money import Money
from apps.events.events import EventCancelled, EventCatalogChanged
from apps.events.models import Event, PriceAssignment, PriceTier
from apps.organizations.models import Organization
from apps.venues.models import GeneralAdmissionZone, Seat, Venue

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    Event.Status.DRAFT: {Event.Status.PUBLISHED, Event.Status.CANCELLED},
    Event.Status.PUBLISHED: {Event.Status.ON_SALE, Event.Status.CANCELLED},
    Event.Status.ON_SALE: {Event.Status.SOLD_OUT, Event.Status.FINISHED, Event.Status.CANCELLED},
    Event.Status.SOLD_OUT: {Event.Status.ON_SALE, Event.Status.FINISHED, Event.Status.CANCELLED},
    Event.Status.FINISHED: set(),
    Event.Status.CANCELLED: set(),
}


def create_event(
    *,
    organization: Organization,
    venue: Venue,
    name: str,
    starts_at: datetime,
    ends_at: datetime,
    description: str = "",
    category: str = Event.Category.OTHER,
    max_tickets_per_person: int | None = None,
) -> Event:
    if ends_at <= starts_at:
        raise ValidationError("ends_at must be after starts_at.")
    if venue.organization_id != organization.id:
        raise ValidationError("The venue does not belong to this organization.")

    return Event.objects.create(
        organization=organization,
        venue=venue,
        name=name,
        description=description,
        category=category,
        starts_at=starts_at,
        ends_at=ends_at,
        max_tickets_per_person=max_tickets_per_person,
    )


def create_price_tier(*, event: Event, name: str, price: Money, color: str) -> PriceTier:
    price_tier = PriceTier.objects.create(
        event=event,
        name=name,
        price_amount=price.amount,
        price_currency=price.currency,
        color=color,
    )
    transaction.on_commit(lambda: dispatch(EventCatalogChanged(event_id=event.id)))
    return price_tier


def assign_seats_to_tier(*, price_tier: PriceTier, seats: list[Seat]) -> list[PriceAssignment]:
    event = price_tier.event
    for seat in seats:
        if seat.row.section.venue_id != event.venue_id:
            raise ValidationError(f"Seat {seat.id} does not belong to this event's venue.")

    PriceAssignment.objects.filter(event=event, seat__in=seats).delete()
    return PriceAssignment.objects.bulk_create(
        PriceAssignment(event=event, price_tier=price_tier, seat=seat) for seat in seats
    )


def assign_zones_to_tier(
    *, price_tier: PriceTier, zones: list[GeneralAdmissionZone]
) -> list[PriceAssignment]:
    event = price_tier.event
    for zone in zones:
        if zone.venue_id != event.venue_id:
            raise ValidationError(f"Zone {zone.id} does not belong to this event's venue.")

    PriceAssignment.objects.filter(event=event, zone__in=zones).delete()
    return PriceAssignment.objects.bulk_create(
        PriceAssignment(event=event, price_tier=price_tier, zone=zone) for zone in zones
    )


@transaction.atomic
def transition_event(*, event: Event, to_status: str) -> Event:
    if to_status not in ALLOWED_TRANSITIONS.get(event.status, set()):
        raise ConflictError(f"Cannot transition event from {event.status!r} to {to_status!r}.")

    if to_status == Event.Status.ON_SALE and settings.PAYMENT_GATEWAY_BACKEND != "fake":
        if not event.organization.charges_enabled:
            raise ConflictError(
                "Connect a Stripe account that can accept payments before going on sale."
            )

    event.status = to_status
    event.save(update_fields=["status"])

    if to_status == Event.Status.PUBLISHED:
        from apps.inventory.tasks import generate_event_inventory_task

        transaction.on_commit(lambda: generate_event_inventory_task.delay(str(event.id)))

    if to_status == Event.Status.CANCELLED:
        transaction.on_commit(lambda: dispatch(EventCancelled(event_id=event.id)))

    transaction.on_commit(lambda: dispatch(EventCatalogChanged(event_id=event.id)))
    return event
