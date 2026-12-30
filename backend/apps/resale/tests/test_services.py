from decimal import Decimal

import pytest

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.common.exceptions import ConflictError, PermissionDeniedError, ValidationError
from apps.orders.models import Order
from apps.resale.models import Listing
from apps.resale.services import (
    cancel_listing,
    create_listing,
    fulfill_resale_purchase,
    purchase_listing,
    release_stale_listings,
)
from apps.tickets.models import Ticket
from apps.tickets.services import StaleTicketVersionError, qr_payload_for, verify_ticket_qr


@pytest.mark.django_db
def test_create_listing_at_face_value(ticket: Ticket, seller: User) -> None:
    listing = create_listing(ticket=ticket, seller=seller, price_amount=Decimal("50.00"))

    assert listing.status == Listing.Status.LISTED
    assert listing.price_amount == Decimal("50.00")
    assert listing.price_currency == "USD"


@pytest.mark.django_db
def test_create_listing_rejects_a_price_above_face_value(ticket: Ticket, seller: User) -> None:
    with pytest.raises(ValidationError):
        create_listing(ticket=ticket, seller=seller, price_amount=Decimal("50.01"))


@pytest.mark.django_db
def test_create_listing_rejects_a_non_positive_price(ticket: Ticket, seller: User) -> None:
    with pytest.raises(ValidationError):
        create_listing(ticket=ticket, seller=seller, price_amount=Decimal("0.00"))


@pytest.mark.django_db
def test_create_listing_rejects_a_non_owner(ticket: Ticket) -> None:
    outsider = register_user(email="outsider@example.com", password="a-strong-password-1")

    with pytest.raises(PermissionDeniedError):
        create_listing(ticket=ticket, seller=outsider, price_amount=Decimal("40.00"))


@pytest.mark.django_db
def test_create_listing_rejects_a_second_active_listing_for_the_same_ticket(
    ticket: Ticket, seller: User
) -> None:
    create_listing(ticket=ticket, seller=seller, price_amount=Decimal("40.00"))

    with pytest.raises(ConflictError):
        create_listing(ticket=ticket, seller=seller, price_amount=Decimal("30.00"))


@pytest.mark.django_db
def test_cancel_listing_lets_another_listing_be_created(ticket: Ticket, seller: User) -> None:
    listing = create_listing(ticket=ticket, seller=seller, price_amount=Decimal("40.00"))

    cancelled = cancel_listing(listing=listing, seller=seller)

    assert cancelled.status == Listing.Status.CANCELLED
    create_listing(ticket=ticket, seller=seller, price_amount=Decimal("30.00"))


@pytest.mark.django_db
def test_purchase_listing_creates_a_resale_order_through_the_same_checkout(
    ticket: Ticket, seller: User, buyer: User
) -> None:
    listing = create_listing(ticket=ticket, seller=seller, price_amount=Decimal("40.00"))

    order = purchase_listing(listing=listing, buyer=buyer)

    assert order.kind == Order.Kind.RESALE
    assert order.buyer_id == buyer.id
    assert order.total_amount == Decimal("40.00")
    assert order.hold is None
    assert order.items.count() == 1
    listing.refresh_from_db()
    assert listing.status == Listing.Status.SOLD
    assert listing.order_id == order.id


@pytest.mark.django_db
def test_purchase_listing_rejects_buying_your_own_listing(ticket: Ticket, seller: User) -> None:
    listing = create_listing(ticket=ticket, seller=seller, price_amount=Decimal("40.00"))

    with pytest.raises(ValidationError):
        purchase_listing(listing=listing, buyer=seller)


@pytest.mark.django_db
def test_purchase_listing_rejects_an_already_sold_listing(
    ticket: Ticket, seller: User, buyer: User
) -> None:
    listing = create_listing(ticket=ticket, seller=seller, price_amount=Decimal("40.00"))
    purchase_listing(listing=listing, buyer=buyer)
    another_buyer = register_user(email="another@example.com", password="a-strong-password-1")

    with pytest.raises(ConflictError):
        purchase_listing(listing=listing, buyer=another_buyer)


@pytest.mark.django_db
def test_fulfill_resale_purchase_transfers_the_ticket_and_invalidates_the_old_qr(
    ticket: Ticket, seller: User, buyer: User
) -> None:
    old_payload = qr_payload_for(ticket=ticket)
    listing = create_listing(ticket=ticket, seller=seller, price_amount=Decimal("40.00"))
    order = purchase_listing(listing=listing, buyer=buyer)

    settled = fulfill_resale_purchase(order_id=order.id)

    assert settled is True
    ticket.refresh_from_db()
    assert ticket.owner_id == buyer.id
    with pytest.raises(StaleTicketVersionError):
        verify_ticket_qr(payload=old_payload)
    listing.refresh_from_db()
    assert listing.seller_payout_amount == Decimal("38.00")
    assert listing.payout_settled_at is not None


@pytest.mark.django_db
def test_fulfill_resale_purchase_is_idempotent(ticket: Ticket, seller: User, buyer: User) -> None:
    listing = create_listing(ticket=ticket, seller=seller, price_amount=Decimal("40.00"))
    order = purchase_listing(listing=listing, buyer=buyer)

    assert fulfill_resale_purchase(order_id=order.id) is True
    assert fulfill_resale_purchase(order_id=order.id) is False


@pytest.mark.django_db
def test_release_stale_listings_reverts_a_sold_listing_whose_order_expired(
    ticket: Ticket, seller: User, buyer: User
) -> None:
    listing = create_listing(ticket=ticket, seller=seller, price_amount=Decimal("40.00"))
    order = purchase_listing(listing=listing, buyer=buyer)
    Order.objects.filter(id=order.id).update(status=Order.Status.EXPIRED)

    released = release_stale_listings()

    listing.refresh_from_db()
    assert released == 1
    assert listing.status == Listing.Status.LISTED
    assert listing.order_id is None
