import uuid

from django.db.models import QuerySet

from apps.common.exceptions import NotFoundError
from apps.events.models import Event, PriceAssignment, PriceTier
from apps.organizations.models import Organization

EVENT_ORDERING_FIELDS = ("name", "starts_at", "status", "created_at")


def list_events_for_organization(
    *,
    organization: Organization,
    status: str | None = None,
    search: str | None = None,
    ordering: str = "starts_at",
) -> QuerySet[Event]:
    events = Event.objects.filter(organization=organization).select_related("venue")
    if status:
        events = events.filter(status=status)
    if search:
        events = events.filter(name__icontains=search)
    return events.order_by(ordering)


def get_event_for_organization(*, organization: Organization, event_id: uuid.UUID | str) -> Event:
    event = (
        Event.objects.filter(organization=organization, id=event_id).select_related("venue").first()
    )
    if event is None:
        raise NotFoundError("Event not found.")
    return event


def get_event_by_id(*, event_id: uuid.UUID | str) -> Event | None:
    return Event.objects.filter(id=event_id).select_related("venue").first()


def list_price_tiers_for_event(*, event: Event) -> QuerySet[PriceTier]:
    return PriceTier.objects.filter(event=event).order_by("name")


def get_price_tier_for_event(*, event: Event, price_tier_id: uuid.UUID | str) -> PriceTier:
    price_tier = PriceTier.objects.filter(event=event, id=price_tier_id).first()
    if price_tier is None:
        raise NotFoundError("Price tier not found.")
    return price_tier


def list_price_assignments_for_event(*, event: Event) -> QuerySet[PriceAssignment]:
    return PriceAssignment.objects.filter(event=event).select_related("price_tier")
