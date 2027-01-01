from datetime import UTC, datetime
from decimal import Decimal

import pytest

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.analytics.models import DailySalesStat
from apps.analytics.services import recompute_daily_sales_for_event
from apps.analytics.tests.conftest import make_paid_order
from apps.events.models import Event, TicketType
from apps.inventory.services import hold_seats
from apps.orders.services import create_order_from_hold
from apps.resale.services import create_listing, fulfill_resale_purchase, purchase_listing
from apps.tickets.services import issue_tickets_for_order
from apps.venues.models import Seat


@pytest.mark.django_db
def test_recompute_groups_by_date_and_tier(
    on_sale_event: Event, ticket_type: TicketType, vip_tier: TicketType, buyer: User
) -> None:
    seats = list(Seat.objects.filter(event_seats__event=on_sale_event).order_by("label"))
    day_one = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)
    day_two = datetime(2027, 1, 2, 12, 0, tzinfo=UTC)
    make_paid_order(event=on_sale_event, buyer=buyer, seat=seats[0], created_at=day_one)
    make_paid_order(event=on_sale_event, buyer=buyer, seat=seats[2], created_at=day_two)

    updated = recompute_daily_sales_for_event(event=on_sale_event)

    assert updated == 2
    general_stat = DailySalesStat.objects.get(event=on_sale_event, ticket_type=ticket_type)
    vip_stat = DailySalesStat.objects.get(event=on_sale_event, ticket_type=vip_tier)
    assert general_stat.date.isoformat() == "2027-01-01"
    assert general_stat.tickets_sold == 1
    assert general_stat.revenue_amount == Decimal("50.00")
    assert vip_stat.date.isoformat() == "2027-01-02"
    assert vip_stat.revenue_amount == Decimal("100.00")


@pytest.mark.django_db
def test_recompute_is_idempotent(on_sale_event: Event, buyer: User) -> None:
    seats = list(Seat.objects.filter(event_seats__event=on_sale_event).order_by("label"))
    make_paid_order(
        event=on_sale_event, buyer=buyer, seat=seats[0], created_at=datetime(2027, 1, 1, tzinfo=UTC)
    )

    recompute_daily_sales_for_event(event=on_sale_event)
    recompute_daily_sales_for_event(event=on_sale_event)

    assert DailySalesStat.objects.filter(event=on_sale_event).count() == 1
    stat = DailySalesStat.objects.get(event=on_sale_event)
    assert stat.tickets_sold == 1


@pytest.mark.django_db
def test_recompute_ignores_unpaid_orders(on_sale_event: Event, buyer: User) -> None:
    seats = list(Seat.objects.filter(event_seats__event=on_sale_event).order_by("label"))
    hold = hold_seats(event=on_sale_event, user=buyer, seat_ids=[seats[0].id])
    create_order_from_hold(hold=hold, user=buyer)

    updated = recompute_daily_sales_for_event(event=on_sale_event)

    assert updated == 0
    assert DailySalesStat.objects.filter(event=on_sale_event).count() == 0


@pytest.mark.django_db
def test_recompute_ignores_resale_orders(
    on_sale_event: Event, ticket_type: TicketType, buyer: User
) -> None:
    seats = list(Seat.objects.filter(event_seats__event=on_sale_event).order_by("label"))
    primary_order = make_paid_order(
        event=on_sale_event, buyer=buyer, seat=seats[0], created_at=datetime(2027, 1, 1, tzinfo=UTC)
    )
    ticket = issue_tickets_for_order(order=primary_order)[0]
    resale_buyer = register_user(email="resale-buyer@example.com", password="a-strong-password-1")
    listing = create_listing(ticket=ticket, seller=buyer, price_amount=Decimal("40.00"))
    resale_order = purchase_listing(listing=listing, buyer=resale_buyer)
    resale_order.status = "paid"
    resale_order.save(update_fields=["status"])
    fulfill_resale_purchase(order_id=resale_order.id)

    recompute_daily_sales_for_event(event=on_sale_event)

    stat = DailySalesStat.objects.get(event=on_sale_event, ticket_type=ticket_type)
    assert stat.tickets_sold == 1
    assert stat.revenue_amount == Decimal("50.00")
