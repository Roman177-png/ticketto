import uuid

from django.db.models import QuerySet

from apps.common.exceptions import NotFoundError
from apps.resale.models import Listing


def get_listing_by_id(*, listing_id: uuid.UUID | str) -> Listing:
    listing = Listing.objects.select_related("ticket", "seller").filter(id=listing_id).first()
    if listing is None:
        raise NotFoundError("Listing not found.")
    return listing


def get_active_listing_for_ticket(*, ticket_id: uuid.UUID | str) -> Listing | None:
    return Listing.objects.filter(ticket_id=ticket_id, status=Listing.Status.LISTED).first()


def get_listing_for_order(*, order_id: uuid.UUID | str) -> Listing | None:
    return Listing.objects.select_related("ticket").filter(order_id=order_id).first()


def list_active_listings_for_event(*, event_id: uuid.UUID | str) -> QuerySet[Listing]:
    return (
        Listing.objects.filter(ticket__event_id=event_id, status=Listing.Status.LISTED)
        .select_related("ticket", "ticket__seat", "ticket__seat__row")
        .order_by("price_amount")
    )
