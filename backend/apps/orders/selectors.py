import uuid
from dataclasses import dataclass

from django.db.models import QuerySet
from django.utils import timezone

from apps.accounts.models import User
from apps.common.exceptions import NotFoundError
from apps.events.models import Event, TicketType
from apps.orders.models import DiscountCode, Order, OrderItem


def get_order_for_buyer(*, order_id: uuid.UUID | str, buyer: User) -> Order:
    order = (
        Order.objects.filter(id=order_id, buyer=buyer)
        .select_related("event", "discount_code")
        .prefetch_related("items")
        .first()
    )
    if order is None:
        raise NotFoundError("Order not found.")
    return order


def get_order_by_id(*, order_id: uuid.UUID | str) -> Order | None:
    return (
        Order.objects.filter(id=order_id)
        .select_related("event", "buyer")
        .prefetch_related("items")
        .first()
    )


def list_orders_for_buyer(*, buyer: User) -> QuerySet[Order]:
    return Order.objects.filter(buyer=buyer).select_related("event").order_by("-created_at")


def list_paid_order_ids_for_event(*, event_id: uuid.UUID | str) -> list[uuid.UUID]:
    return list(
        Order.objects.filter(event_id=event_id, status=Order.Status.PAID).values_list(
            "id", flat=True
        )
    )


@dataclass(frozen=True, slots=True)
class CancellationRefundReport:
    total: int
    refunded: int
    pending: int


def get_cancellation_refund_report(*, event_id: uuid.UUID | str) -> CancellationRefundReport:
    orders = Order.objects.filter(
        event_id=event_id, status__in=(Order.Status.PAID, Order.Status.REFUNDED)
    )
    refunded = orders.filter(status=Order.Status.REFUNDED).count()
    pending = orders.filter(status=Order.Status.PAID).count()
    return CancellationRefundReport(total=refunded + pending, refunded=refunded, pending=pending)


def count_ticket_type_units_ordered_by_buyer(*, ticket_type: TicketType, buyer: User) -> int:
    """Units of this ticket type already booked into a pending, awaiting-payment or
    paid order for this buyer. Used alongside active-hold counts to enforce
    per-buyer limits without double-counting once a hold has become an order."""
    return OrderItem.objects.filter(
        ticket_type=ticket_type,
        order__buyer=buyer,
        order__status__in=(Order.Status.PENDING, Order.Status.AWAITING_PAYMENT, Order.Status.PAID),
    ).count()


def get_active_discount_code(*, event: Event, code: str) -> DiscountCode:
    now = timezone.now()
    discount_code = DiscountCode.objects.filter(
        event=event, code__iexact=code, valid_from__lte=now, valid_until__gte=now
    ).first()
    if discount_code is None:
        raise NotFoundError("Discount code not found or not active.")
    return discount_code
