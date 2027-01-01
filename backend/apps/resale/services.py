import uuid
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.common.exceptions import ConflictError, PermissionDeniedError, ValidationError
from apps.orders.models import Order, OrderItem
from apps.resale.models import Listing
from apps.resale.selectors import get_active_listing_for_ticket, get_listing_for_order
from apps.tickets.models import Ticket
from apps.tickets.services import reissue_ticket_to

PLATFORM_RESALE_FEE_RATE = Decimal("0.05")
RESALE_ORDER_LIFETIME = timedelta(minutes=10)

_CENTS = Decimal("0.01")


def _round(amount: Decimal) -> Decimal:
    return amount.quantize(_CENTS, rounding=ROUND_HALF_UP)


def create_listing(*, ticket: Ticket, seller: User, price_amount: Decimal) -> Listing:
    if ticket.owner_id != seller.id:
        raise PermissionDeniedError("You don't own this ticket.")
    if ticket.status != Ticket.Status.VALID:
        raise ValidationError("Only a valid ticket can be listed for resale.")
    if get_active_listing_for_ticket(ticket_id=ticket.id) is not None:
        raise ConflictError("This ticket already has an active listing.")

    face_value = ticket.order_item.unit_price_amount
    if price_amount <= 0 or price_amount > face_value:
        raise ValidationError(
            f"Resale price can't exceed the original face value "
            f"({face_value} {ticket.order_item.unit_price_currency})."
        )

    return Listing.objects.create(
        ticket=ticket,
        seller=seller,
        price_amount=price_amount,
        price_currency=ticket.order_item.unit_price_currency,
    )


@transaction.atomic
def cancel_listing(*, listing: Listing, seller: User) -> Listing:
    listing = Listing.objects.select_for_update(of=("self",)).get(id=listing.id)
    if listing.seller_id != seller.id:
        raise PermissionDeniedError("This listing doesn't belong to you.")
    if listing.status != Listing.Status.LISTED:
        raise ConflictError("Only an active listing can be cancelled.")

    listing.status = Listing.Status.CANCELLED
    listing.save(update_fields=["status"])
    return listing


@transaction.atomic
def purchase_listing(*, listing: Listing, buyer: User) -> Order:
    listing = Listing.objects.select_for_update(of=("self",)).select_related("ticket").get(
        id=listing.id
    )
    if listing.status != Listing.Status.LISTED:
        raise ConflictError("This listing is no longer available.")
    if listing.seller_id == buyer.id:
        raise ValidationError("You can't buy your own listing.")

    ticket = listing.ticket
    order = Order.objects.create(
        event=ticket.event,
        buyer=buyer,
        kind=Order.Kind.RESALE,
        currency=listing.price_currency,
        subtotal_amount=listing.price_amount,
        discount_amount=Decimal(0),
        service_fee_amount=Decimal(0),
        total_amount=listing.price_amount,
        expires_at=timezone.now() + RESALE_ORDER_LIFETIME,
    )
    OrderItem.objects.create(
        order=order,
        seat=ticket.seat,
        ticket_type=ticket.order_item.ticket_type,
        unit_price_amount=listing.price_amount,
        unit_price_currency=listing.price_currency,
    )

    listing.status = Listing.Status.SOLD
    listing.order = order
    listing.save(update_fields=["status", "order"])
    return order


@transaction.atomic
def fulfill_resale_purchase(*, order_id: uuid.UUID | str) -> bool:
    # idempotent: a retried task after the listing is already settled is a no-op
    listing = get_listing_for_order(order_id=order_id)
    if listing is None or listing.payout_settled_at is not None:
        return False

    order = listing.order
    assert order is not None
    reissue_ticket_to(ticket=listing.ticket, new_owner=order.buyer)

    fee = _round(listing.price_amount * PLATFORM_RESALE_FEE_RATE)
    listing.seller_payout_amount = listing.price_amount - fee
    listing.payout_settled_at = timezone.now()
    listing.save(update_fields=["seller_payout_amount", "payout_settled_at"])

    from apps.tickets.tasks import generate_ticket_pdf_task

    transaction.on_commit(lambda: generate_ticket_pdf_task.delay(str(listing.ticket_id)))
    return True


def release_stale_listings() -> int:
    # a resale order that expired or was cancelled before payment leaves its
    # listing stuck SOLD forever unless something reverts it
    stale_ids = list(
        Listing.objects.filter(
            status=Listing.Status.SOLD,
            order__status__in=(Order.Status.EXPIRED, Order.Status.CANCELLED),
        ).values_list("id", flat=True)
    )
    for listing_id in stale_ids:
        with transaction.atomic():
            listing = Listing.objects.select_for_update().filter(id=listing_id).first()
            if listing is None or listing.status != Listing.Status.SOLD:
                continue
            listing.status = Listing.Status.LISTED
            listing.order = None
            listing.save(update_fields=["status", "order"])
    return len(stale_ids)
