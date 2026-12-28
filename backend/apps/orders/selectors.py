import uuid

from django.db.models import QuerySet
from django.utils import timezone

from apps.accounts.models import User
from apps.common.exceptions import NotFoundError
from apps.events.models import Event
from apps.orders.models import DiscountCode, Order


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


def get_active_discount_code(*, event: Event, code: str) -> DiscountCode:
    now = timezone.now()
    discount_code = DiscountCode.objects.filter(
        event=event, code__iexact=code, valid_from__lte=now, valid_until__gte=now
    ).first()
    if discount_code is None:
        raise NotFoundError("Discount code not found or not active.")
    return discount_code
