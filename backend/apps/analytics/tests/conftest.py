from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from django.core.cache import cache

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.common.money import Money
from apps.events.models import Event, PriceTier
from apps.events.services import (
    assign_seats_to_tier,
    create_event,
    create_price_tier,
    transition_event,
)
from apps.inventory.models import SeatHold
from apps.inventory.services import generate_event_inventory, hold_seats
from apps.orders.models import Order
from apps.orders.services import checkout_order, create_order_from_hold
from apps.organizations.models import Organization
from apps.organizations.services import create_organization
from apps.venues.models import Seat, Venue
from apps.venues.services import create_venue, import_venue_layout


@pytest.fixture(autouse=True)
def _reset_fakes() -> None:
    cache.clear()


@pytest.fixture
def owner() -> User:
    return register_user(email="owner@example.com", password="a-strong-password-1")


@pytest.fixture
def buyer() -> User:
    return register_user(email="buyer@example.com", password="a-strong-password-1")


@pytest.fixture
def organization(owner: User) -> Organization:
    return create_organization(owner=owner, name="Acme Events")


@pytest.fixture
def venue(organization: Organization) -> Venue:
    venue = create_venue(organization=organization, name="Main Hall", city="Warsaw")
    import_venue_layout(
        venue=venue,
        sections=[
            {
                "name": "A",
                "rows": [
                    {
                        "name": "1",
                        "seats": [
                            {"label": str(i), "x": float(i), "y": 0.0, "seat_type": "standard"}
                            for i in range(1, 5)
                        ],
                    }
                ],
            }
        ],
        general_admission_zones=[],
    )
    return venue


@pytest.fixture
def event(organization: Organization, venue: Venue) -> Event:
    starts_at = datetime(2027, 6, 1, 18, 0, tzinfo=UTC)
    return create_event(
        organization=organization,
        venue=venue,
        name="Summer Concert",
        starts_at=starts_at,
        ends_at=starts_at + timedelta(hours=3),
    )


@pytest.fixture
def price_tier(event: Event) -> PriceTier:
    return create_price_tier(
        event=event, name="General", price=Money(Decimal("50.00"), "USD"), color="#c2540f"
    )


@pytest.fixture
def vip_tier(event: Event) -> PriceTier:
    return create_price_tier(
        event=event, name="VIP", price=Money(Decimal("100.00"), "USD"), color="#1d4ed8"
    )


@pytest.fixture
def on_sale_event(event: Event, price_tier: PriceTier, vip_tier: PriceTier) -> Event:
    transition_event(event=event, to_status=Event.Status.PUBLISHED)
    event = transition_event(event=event, to_status=Event.Status.ON_SALE)
    generate_event_inventory(event=event)
    seats = list(Seat.objects.filter(event_seats__event=event).order_by("label"))
    assign_seats_to_tier(price_tier=price_tier, seats=seats[:2])
    assign_seats_to_tier(price_tier=vip_tier, seats=seats[2:])
    return event


def make_paid_order(*, event: Event, buyer: User, seat: Seat, created_at: datetime) -> Order:
    hold = hold_seats(event=event, user=buyer, seat_ids=[seat.id])
    order = create_order_from_hold(hold=hold, user=buyer)
    order = checkout_order(order=order, user=buyer)
    order.status = Order.Status.PAID
    order.save(update_fields=["status"])
    Order.objects.filter(id=order.id).update(created_at=created_at)
    order.refresh_from_db()
    return order


@pytest.fixture
def held_seats(on_sale_event: Event, buyer: User) -> SeatHold:
    seats = list(Seat.objects.filter(event_seats__event=on_sale_event).order_by("label"))
    return hold_seats(event=on_sale_event, user=buyer, seat_ids=[seats[0].id])
