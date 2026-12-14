import uuid

from django.db.models import QuerySet

from apps.common.exceptions import NotFoundError
from apps.events.models import Event, PriceTier
from apps.organizations.models import Organization


def list_events_for_organization(*, organization: Organization) -> QuerySet[Event]:
    return Event.objects.filter(organization=organization).order_by("starts_at")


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
