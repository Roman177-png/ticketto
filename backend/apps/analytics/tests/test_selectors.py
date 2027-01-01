import uuid
from datetime import UTC, datetime

import pytest

from apps.accounts.models import User
from apps.analytics.selectors import (
    get_checkin_rate,
    get_revenue_per_tier,
    get_sales_over_time,
    get_seat_occupancy,
    stream_orders_csv_rows,
)
from apps.analytics.services import recompute_daily_sales_for_event
from apps.analytics.tests.conftest import make_paid_order
from apps.checkin.models import CheckIn
from apps.events.models import Event, TicketType
from apps.inventory.models import EventSeat
from apps.tickets.services import issue_tickets_for_order
from apps.venues.models import Seat


@pytest.mark.django_db
def test_sales_over_time_sums_across_tiers_per_day(
    on_sale_event: Event, buyer: User
) -> None:
    seats = list(Seat.objects.filter(event_seats__event=on_sale_event).order_by("label"))
    day = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)
    make_paid_order(event=on_sale_event, buyer=buyer, seat=seats[0], created_at=day)
    make_paid_order(event=on_sale_event, buyer=buyer, seat=seats[2], created_at=day)
    recompute_daily_sales_for_event(event=on_sale_event)

    points = get_sales_over_time(event=on_sale_event)

    assert len(points) == 1
    assert points[0].date == "2027-01-01"
    assert points[0].tickets_sold == 2


@pytest.mark.django_db
def test_revenue_per_tier_sums_across_days(
    on_sale_event: Event, ticket_type: TicketType, buyer: User
) -> None:
    seats = list(Seat.objects.filter(event_seats__event=on_sale_event).order_by("label"))
    make_paid_order(
        event=on_sale_event, buyer=buyer, seat=seats[0], created_at=datetime(2027, 1, 1, tzinfo=UTC)
    )
    make_paid_order(
        event=on_sale_event, buyer=buyer, seat=seats[1], created_at=datetime(2027, 1, 2, tzinfo=UTC)
    )
    recompute_daily_sales_for_event(event=on_sale_event)

    breakdown = get_revenue_per_tier(event=on_sale_event)
    general = next(row for row in breakdown if row.ticket_type_id == ticket_type.id)

    assert general.tickets_sold == 2
    assert general.revenue_amount == 100


@pytest.mark.django_db
def test_seat_occupancy_reflects_event_seat_status(on_sale_event: Event, buyer: User) -> None:
    seats = list(Seat.objects.filter(event_seats__event=on_sale_event).order_by("label"))
    make_paid_order(
        event=on_sale_event, buyer=buyer, seat=seats[0], created_at=datetime(2027, 1, 1, tzinfo=UTC)
    )
    EventSeat.objects.filter(event=on_sale_event, seat=seats[0]).update(
        status=EventSeat.Status.SOLD
    )

    occupancy = {point.seat_id: point.status for point in get_seat_occupancy(event=on_sale_event)}

    assert occupancy[seats[0].id] == EventSeat.Status.SOLD
    assert occupancy[seats[1].id] == EventSeat.Status.AVAILABLE


@pytest.mark.django_db
def test_checkin_rate_with_no_tickets_is_zero(on_sale_event: Event) -> None:
    rate = get_checkin_rate(event=on_sale_event)

    assert rate.tickets_valid == 0
    assert rate.percentage == 0.0


@pytest.mark.django_db
def test_checkin_rate_reflects_accepted_scans(
    on_sale_event: Event, buyer: User, owner: User
) -> None:
    seats = list(Seat.objects.filter(event_seats__event=on_sale_event).order_by("label"))
    order = make_paid_order(
        event=on_sale_event, buyer=buyer, seat=seats[0], created_at=datetime(2027, 1, 1, tzinfo=UTC)
    )
    ticket = issue_tickets_for_order(order=order)[0]
    CheckIn.objects.create(
        event=on_sale_event,
        ticket=ticket,
        scanned_by=owner,
        device_id="gate-1",
        client_scan_id=uuid.uuid4(),
        scanned_at=datetime.now(tz=UTC),
        result=CheckIn.Result.ACCEPTED,
    )

    rate = get_checkin_rate(event=on_sale_event)

    assert rate.tickets_valid == 1
    assert rate.checked_in == 1
    assert rate.percentage == 100.0


@pytest.mark.django_db
def test_orders_csv_rows_include_a_header_and_one_row_per_order(
    on_sale_event: Event, buyer: User
) -> None:
    seats = list(Seat.objects.filter(event_seats__event=on_sale_event).order_by("label"))
    make_paid_order(
        event=on_sale_event, buyer=buyer, seat=seats[0], created_at=datetime(2027, 1, 1, tzinfo=UTC)
    )
    make_paid_order(
        event=on_sale_event, buyer=buyer, seat=seats[1], created_at=datetime(2027, 1, 2, tzinfo=UTC)
    )

    rows = list(stream_orders_csv_rows(event=on_sale_event))

    assert rows[0] == [
        "order_id",
        "buyer_email",
        "status",
        "total_amount",
        "currency",
        "created_at",
    ]
    assert len(rows) == 3
    assert all(row[1] == buyer.email for row in rows[1:])
