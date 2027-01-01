import uuid
from collections.abc import Generator
from dataclasses import dataclass
from decimal import Decimal

from apps.analytics.models import DailySalesStat
from apps.checkin.models import CheckIn
from apps.events.models import Event
from apps.inventory.models import EventSeat
from apps.orders.models import Order
from apps.tickets.models import Ticket


@dataclass(frozen=True, slots=True)
class DailySalesPoint:
    date: str
    tickets_sold: int
    revenue_amount: Decimal


@dataclass(frozen=True, slots=True)
class TierRevenue:
    ticket_type_id: uuid.UUID
    ticket_type_name: str
    tickets_sold: int
    revenue_amount: Decimal
    revenue_currency: str


@dataclass(frozen=True, slots=True)
class SeatOccupancyPoint:
    seat_id: uuid.UUID
    row_name: str
    seat_label: str
    x: float
    y: float
    status: str


@dataclass(frozen=True, slots=True)
class CheckInRate:
    tickets_valid: int
    checked_in: int
    percentage: float


def list_event_ids_with_paid_primary_orders() -> list[uuid.UUID]:
    return list(
        Order.objects.filter(status=Order.Status.PAID, kind=Order.Kind.PRIMARY)
        .values_list("event_id", flat=True)
        .distinct()
    )


class _DailyTotal:
    __slots__ = ("tickets_sold", "revenue_amount")

    def __init__(self) -> None:
        self.tickets_sold = 0
        self.revenue_amount = Decimal(0)


def get_sales_over_time(*, event: Event) -> list[DailySalesPoint]:
    totals: dict[str, _DailyTotal] = {}
    for row in DailySalesStat.objects.filter(event=event).order_by("date"):
        bucket = totals.setdefault(row.date.isoformat(), _DailyTotal())
        bucket.tickets_sold += row.tickets_sold
        bucket.revenue_amount += row.revenue_amount
    return [
        DailySalesPoint(
            date=date, tickets_sold=total.tickets_sold, revenue_amount=total.revenue_amount
        )
        for date, total in sorted(totals.items())
    ]


class _TierTotal:
    __slots__ = ("name", "tickets_sold", "revenue_amount", "currency")

    def __init__(self, *, name: str, currency: str) -> None:
        self.name = name
        self.currency = currency
        self.tickets_sold = 0
        self.revenue_amount = Decimal(0)


def get_revenue_per_tier(*, event: Event) -> list[TierRevenue]:
    rows = (
        DailySalesStat.objects.filter(event=event)
        .select_related("ticket_type")
        .order_by("ticket_type__name")
    )
    totals: dict[uuid.UUID, _TierTotal] = {}
    for row in rows:
        bucket = totals.setdefault(
            row.ticket_type_id,
            _TierTotal(name=row.ticket_type.name, currency=row.revenue_currency),
        )
        bucket.tickets_sold += row.tickets_sold
        bucket.revenue_amount += row.revenue_amount
    return [
        TierRevenue(
            ticket_type_id=tier_id,
            ticket_type_name=total.name,
            tickets_sold=total.tickets_sold,
            revenue_amount=total.revenue_amount,
            revenue_currency=total.currency,
        )
        for tier_id, total in totals.items()
    ]


def get_seat_occupancy(*, event: Event) -> list[SeatOccupancyPoint]:
    seats = EventSeat.objects.filter(event=event).select_related("seat", "seat__row")
    return [
        SeatOccupancyPoint(
            seat_id=event_seat.seat_id,
            row_name=event_seat.seat.row.name,
            seat_label=event_seat.seat.label,
            x=event_seat.seat.x,
            y=event_seat.seat.y,
            status=event_seat.status,
        )
        for event_seat in seats
    ]


def get_checkin_rate(*, event: Event) -> CheckInRate:
    tickets_valid = Ticket.objects.filter(event=event, status=Ticket.Status.VALID).count()
    checked_in = CheckIn.objects.filter(event=event, result=CheckIn.Result.ACCEPTED).count()
    percentage = (checked_in / tickets_valid * 100) if tickets_valid else 0.0
    return CheckInRate(tickets_valid=tickets_valid, checked_in=checked_in, percentage=percentage)


def stream_orders_csv_rows(*, event: Event) -> Generator[list[object], None, None]:
    yield ["order_id", "buyer_email", "status", "total_amount", "currency", "created_at"]
    orders = (
        Order.objects.filter(event=event)
        .select_related("buyer")
        .order_by("created_at")
        .iterator(chunk_size=2000)
    )
    for order in orders:
        yield [
            str(order.id),
            order.buyer.email,
            order.status,
            str(order.total_amount),
            order.currency,
            order.created_at.isoformat(),
        ]
