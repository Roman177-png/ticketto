import uuid
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone

from apps.accounts.models import User
from apps.billing.services import calculate_service_fee
from apps.common.events import dispatch
from apps.common.exceptions import ConflictError, ValidationError
from apps.common.money import Money
from apps.events.models import Event
from apps.events.selectors import get_price_assignments_for_seats
from apps.inventory.models import EventSeat, GeneralAdmissionHold, SeatHold
from apps.inventory.services import release_general_admission_hold, release_hold
from apps.orders.events import OrderRefunded
from apps.orders.models import DiscountCode, Order, OrderItem

_CENTS = Decimal("0.01")


def _round(amount: Decimal) -> Decimal:
    return amount.quantize(_CENTS, rounding=ROUND_HALF_UP)


def create_discount_code(
    *,
    event: Event,
    code: str,
    kind: str,
    max_uses: int,
    valid_from: datetime,
    valid_until: datetime,
    percent_off: int | None = None,
    amount_off: Decimal | None = None,
    currency: str | None = None,
) -> DiscountCode:
    if valid_until <= valid_from:
        raise ValidationError("valid_until must be after valid_from.")
    if kind == DiscountCode.Kind.PERCENTAGE:
        if percent_off is None or amount_off is not None:
            raise ValidationError("A percentage code needs percent_off only.")
    elif amount_off is None or percent_off is not None or not currency:
        raise ValidationError("A fixed code needs amount_off and currency only.")

    return DiscountCode.objects.create(
        event=event,
        code=code.upper(),
        kind=kind,
        percent_off=percent_off,
        amount_off=amount_off,
        currency=currency or "",
        max_uses=max_uses,
        valid_from=valid_from,
        valid_until=valid_until,
    )


@transaction.atomic
def create_order_from_hold(*, hold: SeatHold, user: User) -> Order:
    if hold.user_id != user.id:
        raise ConflictError("This hold does not belong to you.")
    if hold.status != SeatHold.Status.ACTIVE or hold.expires_at <= timezone.now():
        raise ConflictError("This hold is no longer active.")
    if Order.objects.filter(hold=hold).exists():
        raise ConflictError("An order already exists for this hold.")

    event_seats = list(EventSeat.objects.filter(hold=hold).select_related("seat"))
    seat_ids = [event_seat.seat_id for event_seat in event_seats]
    assignments = get_price_assignments_for_seats(event=hold.event, seat_ids=seat_ids)

    missing = [seat_id for seat_id in seat_ids if seat_id not in assignments]
    if missing:
        raise ValidationError("Some seats in this hold have no price assigned.")

    currencies = {assignment.ticket_type.price_currency for assignment in assignments.values()}
    if len(currencies) > 1:
        raise ValidationError("Seats in this hold have mixed currencies.")
    currency = currencies.pop()

    tier_prices = (assignments[seat_id].ticket_type.price_amount for seat_id in seat_ids)
    subtotal = _round(sum(tier_prices, Decimal(0)))

    order = Order.objects.create(
        event=hold.event,
        buyer=user,
        hold=hold,
        currency=currency,
        subtotal_amount=subtotal,
        discount_amount=Decimal(0),
        service_fee_amount=Decimal(0),
        total_amount=subtotal,
        expires_at=hold.expires_at,
    )
    OrderItem.objects.bulk_create(
        OrderItem(
            order=order,
            seat_id=seat_id,
            ticket_type=assignments[seat_id].ticket_type,
            unit_price_amount=assignments[seat_id].ticket_type.price_amount,
            unit_price_currency=assignments[seat_id].ticket_type.price_currency,
        )
        for seat_id in seat_ids
    )
    return order


@transaction.atomic
def create_order_from_general_admission_hold(*, hold: GeneralAdmissionHold, user: User) -> Order:
    if hold.user_id != user.id:
        raise ConflictError("This hold does not belong to you.")
    if hold.status != GeneralAdmissionHold.Status.ACTIVE or hold.expires_at <= timezone.now():
        raise ConflictError("This hold is no longer active.")
    if Order.objects.filter(ga_hold=hold).exists():
        raise ConflictError("An order already exists for this hold.")

    ticket_type = hold.ticket_type
    subtotal = _round(ticket_type.price_amount * hold.quantity)

    order = Order.objects.create(
        event=hold.event,
        buyer=user,
        ga_hold=hold,
        currency=ticket_type.price_currency,
        subtotal_amount=subtotal,
        discount_amount=Decimal(0),
        service_fee_amount=Decimal(0),
        total_amount=subtotal,
        expires_at=hold.expires_at,
    )
    OrderItem.objects.bulk_create(
        OrderItem(
            order=order,
            seat=None,
            ticket_type=ticket_type,
            unit_price_amount=ticket_type.price_amount,
            unit_price_currency=ticket_type.price_currency,
        )
        for _ in range(hold.quantity)
    )
    return order


def _discount_amount_for(*, discount_code: DiscountCode, subtotal: Decimal) -> Decimal:
    if discount_code.kind == DiscountCode.Kind.PERCENTAGE:
        assert discount_code.percent_off is not None
        amount = subtotal * Decimal(discount_code.percent_off) / Decimal(100)
    else:
        assert discount_code.amount_off is not None
        amount = discount_code.amount_off
    return min(_round(amount), subtotal)


@transaction.atomic
def apply_discount_code(*, order: Order, user: User, code: str) -> Order:
    if order.buyer_id != user.id:
        raise ConflictError("This order does not belong to you.")
    if order.status != Order.Status.PENDING:
        raise ConflictError("Discount codes can only be applied before checkout.")
    if order.discount_code_id is not None:
        raise ConflictError("A discount code is already applied to this order.")

    now = timezone.now()
    discount_code = DiscountCode.objects.filter(
        event=order.event, code__iexact=code, valid_from__lte=now, valid_until__gte=now
    ).first()
    if discount_code is None:
        raise ValidationError("This discount code is not valid.")
    if discount_code.kind == DiscountCode.Kind.FIXED and discount_code.currency != order.currency:
        raise ValidationError("This discount code is in a different currency.")

    # Conditional UPDATE: the WHERE clause only matches rows still under the limit,
    # so concurrent requests racing for the last use leave exactly one winner.
    updated = DiscountCode.objects.filter(id=discount_code.id, used_count__lt=F("max_uses")).update(
        used_count=F("used_count") + 1
    )
    if updated == 0:
        raise ConflictError("This discount code has reached its usage limit.")

    discount_amount = _discount_amount_for(
        discount_code=discount_code, subtotal=order.subtotal_amount
    )
    order.discount_code = discount_code
    order.discount_amount = discount_amount
    order.total_amount = _round(order.subtotal_amount - discount_amount + order.service_fee_amount)
    order.save(update_fields=["discount_code", "discount_amount", "total_amount"])
    return order


def _hold_is_stale(hold: SeatHold | GeneralAdmissionHold | None, *, active_status: str) -> bool:
    if hold is None:
        return False
    return hold.status != active_status or hold.expires_at <= timezone.now()


def checkout_order(*, order: Order, user: User) -> Order:
    # The hold-expired branch commits its own EXPIRED status in its own transaction
    # before raising, so that status change survives the ConflictError unwinding
    # a would-be outer transaction (a single atomic block around both would roll
    # the save back too, since Postgres aborts the whole transaction on error).
    hold_is_stale = False
    with transaction.atomic():
        order = (
            Order.objects.select_for_update(of=("self",))
            .select_related("hold", "ga_hold")
            .get(id=order.id)
        )
        if order.buyer_id != user.id:
            raise ConflictError("This order does not belong to you.")
        if order.status != Order.Status.PENDING:
            raise ConflictError("This order has already been checked out.")
        hold_is_stale = _hold_is_stale(
            order.hold, active_status=SeatHold.Status.ACTIVE
        ) or _hold_is_stale(order.ga_hold, active_status=GeneralAdmissionHold.Status.ACTIVE)
        if hold_is_stale:
            order.status = Order.Status.EXPIRED
            order.save(update_fields=["status"])

    if hold_is_stale:
        raise ConflictError("The seat hold for this order has expired.")

    with transaction.atomic():
        net = order.subtotal_amount - order.discount_amount
        ticket_count = order.items.count()
        fee = calculate_service_fee(
            net_subtotal=Money(net, order.currency), ticket_count=ticket_count
        )
        order.platform_commission_amount = fee.platform_commission.amount
        order.payment_markup_amount = fee.payment_markup.amount
        order.service_fee_amount = fee.total.amount
        order.total_amount = _round(net + fee.total.amount)
        order.status = Order.Status.AWAITING_PAYMENT
        order.save(
            update_fields=[
                "platform_commission_amount",
                "payment_markup_amount",
                "service_fee_amount",
                "total_amount",
                "status",
            ]
        )
    return order


@transaction.atomic
def cancel_order(*, order: Order, user: User) -> Order:
    order = (
        Order.objects.select_for_update(of=("self",))
        .select_related("hold", "ga_hold")
        .get(id=order.id)
    )
    if order.buyer_id != user.id:
        raise ConflictError("This order does not belong to you.")
    if order.status not in (Order.Status.PENDING, Order.Status.AWAITING_PAYMENT):
        raise ConflictError("This order can no longer be cancelled.")

    order.status = Order.Status.CANCELLED
    order.save(update_fields=["status"])
    if order.hold is not None and order.hold.status == SeatHold.Status.ACTIVE:
        release_hold(hold=order.hold, user=user)
    elif order.ga_hold is not None and order.ga_hold.status == GeneralAdmissionHold.Status.ACTIVE:
        release_general_admission_hold(hold=order.ga_hold, user=user)
    return order


@transaction.atomic
def refund_order_after_event_cancellation(*, order_id: uuid.UUID | str) -> bool:
    """Idempotent: a retried task, or this order already handled by an earlier
    attempt, is a no-op rather than a double refund."""
    order = Order.objects.select_for_update(of=("self",)).filter(id=order_id).first()
    if order is None or order.status != Order.Status.PAID:
        return False

    order.status = Order.Status.REFUNDED
    order.save(update_fields=["status"])
    transaction.on_commit(lambda: dispatch(OrderRefunded(order_id=order.id)))
    return True


def expire_stale_orders() -> int:
    """Celery-beat sweep: an order whose hold expired or was released without ever
    reaching payment has no seats or tickets behind it anymore, so it can't be paid
    for. A resale order has no hold at all, so it's caught by its own expiry instead."""
    stale_ids = list(
        Order.objects.filter(status__in=(Order.Status.PENDING, Order.Status.AWAITING_PAYMENT))
        .filter(
            Q(hold__status__in=(SeatHold.Status.EXPIRED, SeatHold.Status.RELEASED))
            | Q(
                ga_hold__status__in=(
                    GeneralAdmissionHold.Status.EXPIRED,
                    GeneralAdmissionHold.Status.RELEASED,
                )
            )
            | Q(hold__isnull=True, ga_hold__isnull=True, expires_at__lte=timezone.now())
        )
        .values_list("id", flat=True)
    )
    for order_id in stale_ids:
        with transaction.atomic():
            order = Order.objects.select_for_update().filter(id=order_id).first()
            if order is None or order.status not in (
                Order.Status.PENDING,
                Order.Status.AWAITING_PAYMENT,
            ):
                continue
            order.status = Order.Status.EXPIRED
            order.save(update_fields=["status"])
    return len(stale_ids)
