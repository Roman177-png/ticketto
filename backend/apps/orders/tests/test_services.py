import threading
from datetime import timedelta
from decimal import Decimal

import pytest
from django.db import close_old_connections, connection
from django.utils import timezone

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.common.exceptions import ConflictError, ValidationError
from apps.common.money import Money
from apps.events.models import Event
from apps.events.services import (
    assign_seats_to_tier,
    create_event,
    create_price_tier,
    transition_event,
)
from apps.inventory.models import SeatHold
from apps.inventory.services import generate_event_inventory, hold_seats, release_hold
from apps.orders.models import DiscountCode, Order
from apps.orders.services import (
    apply_discount_code,
    cancel_order,
    checkout_order,
    create_discount_code,
    create_order_from_hold,
    expire_stale_orders,
    refund_order_after_event_cancellation,
)
from apps.organizations.models import Organization
from apps.venues.models import Seat
from apps.venues.services import create_venue, import_venue_layout


@pytest.mark.django_db
def test_create_order_from_hold_snapshots_the_price(held_seats: SeatHold, buyer: User) -> None:
    order = create_order_from_hold(hold=held_seats, user=buyer)

    assert order.status == Order.Status.PENDING
    assert order.subtotal_amount == Decimal("50.00")
    assert order.total_amount == Decimal("50.00")
    assert order.items.count() == 1


@pytest.mark.django_db
def test_create_order_rejects_another_users_hold(held_seats: SeatHold) -> None:
    other_buyer = register_user(email="other@example.com", password="a-strong-password-1")

    with pytest.raises(ConflictError):
        create_order_from_hold(hold=held_seats, user=other_buyer)


@pytest.mark.django_db
def test_create_order_rejects_an_expired_hold(held_seats: SeatHold, buyer: User) -> None:
    SeatHold.objects.filter(id=held_seats.id).update(
        expires_at=timezone.now() - timedelta(minutes=1)
    )
    held_seats.refresh_from_db()

    with pytest.raises(ConflictError):
        create_order_from_hold(hold=held_seats, user=buyer)


@pytest.mark.django_db
def test_create_order_rejects_a_hold_that_already_has_an_order(
    held_seats: SeatHold, buyer: User
) -> None:
    create_order_from_hold(hold=held_seats, user=buyer)

    with pytest.raises(ConflictError):
        create_order_from_hold(hold=held_seats, user=buyer)


@pytest.mark.django_db
def test_checkout_order_applies_the_service_fee(held_seats: SeatHold, buyer: User) -> None:
    order = create_order_from_hold(hold=held_seats, user=buyer)

    checked_out = checkout_order(order=order, user=buyer)

    assert checked_out.status == Order.Status.AWAITING_PAYMENT
    assert checked_out.platform_commission_amount == Decimal("1.00")
    assert checked_out.payment_markup_amount == Decimal("0.95")
    assert checked_out.service_fee_amount == Decimal("1.95")
    assert checked_out.total_amount == Decimal("51.95")


@pytest.mark.django_db
def test_checkout_order_charges_no_fee_for_a_free_ticket(
    on_sale_event: Event, buyer: User
) -> None:
    from apps.events.models import PriceTier

    PriceTier.objects.filter(event=on_sale_event).update(price_amount=Decimal("0.00"))
    seats = list(Seat.objects.filter(event_seats__event=on_sale_event).order_by("label"))
    hold = hold_seats(event=on_sale_event, user=buyer, seat_ids=[seats[0].id])
    order = create_order_from_hold(hold=hold, user=buyer)

    checked_out = checkout_order(order=order, user=buyer)

    assert checked_out.service_fee_amount == Decimal("0.00")
    assert checked_out.total_amount == Decimal("0.00")


@pytest.mark.django_db
def test_checkout_order_twice_conflicts(held_seats: SeatHold, buyer: User) -> None:
    order = create_order_from_hold(hold=held_seats, user=buyer)
    checkout_order(order=order, user=buyer)

    with pytest.raises(ConflictError):
        checkout_order(order=order, user=buyer)


@pytest.mark.django_db
def test_checkout_order_expires_when_the_hold_has_expired(
    held_seats: SeatHold, buyer: User
) -> None:
    order = create_order_from_hold(hold=held_seats, user=buyer)
    SeatHold.objects.filter(id=held_seats.id).update(
        expires_at=timezone.now() - timedelta(minutes=1)
    )

    with pytest.raises(ConflictError):
        checkout_order(order=order, user=buyer)

    assert Order.objects.get(id=order.id).status == Order.Status.EXPIRED


@pytest.mark.django_db
def test_cancel_order_releases_the_hold(held_seats: SeatHold, buyer: User) -> None:
    order = create_order_from_hold(hold=held_seats, user=buyer)

    cancelled = cancel_order(order=order, user=buyer)

    assert cancelled.status == Order.Status.CANCELLED
    assert SeatHold.objects.get(id=held_seats.id).status == SeatHold.Status.RELEASED


@pytest.mark.django_db
def test_expire_stale_orders_flips_orders_whose_hold_is_gone(
    held_seats: SeatHold, buyer: User
) -> None:
    order = create_order_from_hold(hold=held_seats, user=buyer)
    release_hold(hold=held_seats, user=buyer)

    expired = expire_stale_orders()

    assert expired == 1
    assert Order.objects.get(id=order.id).status == Order.Status.EXPIRED


@pytest.mark.django_db
def test_apply_percentage_discount_code(
    held_seats: SeatHold, buyer: User, on_sale_event: Event
) -> None:
    order = create_order_from_hold(hold=held_seats, user=buyer)
    now = timezone.now()
    create_discount_code(
        event=on_sale_event,
        code="SAVE10",
        kind=DiscountCode.Kind.PERCENTAGE,
        percent_off=10,
        max_uses=5,
        valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=1),
    )

    order = apply_discount_code(order=order, user=buyer, code="save10")

    assert order.discount_amount == Decimal("5.00")
    assert order.total_amount == Decimal("45.00")


@pytest.mark.django_db
def test_apply_discount_code_rejects_an_exhausted_code(
    held_seats: SeatHold, buyer: User, on_sale_event: Event
) -> None:
    order = create_order_from_hold(hold=held_seats, user=buyer)
    now = timezone.now()
    code = create_discount_code(
        event=on_sale_event,
        code="ONEUSE",
        kind=DiscountCode.Kind.FIXED,
        amount_off=Decimal("5.00"),
        currency="USD",
        max_uses=1,
        valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=1),
    )
    DiscountCode.objects.filter(id=code.id).update(used_count=1)

    with pytest.raises(ConflictError):
        apply_discount_code(order=order, user=buyer, code="ONEUSE")


@pytest.mark.django_db
def test_apply_discount_code_rejects_an_unknown_code(held_seats: SeatHold, buyer: User) -> None:
    order = create_order_from_hold(hold=held_seats, user=buyer)

    with pytest.raises(ValidationError):
        apply_discount_code(order=order, user=buyer, code="NOPE")


@pytest.mark.django_db(transaction=True)
def test_discount_code_race_allows_exactly_one_use(organization: Organization) -> None:
    venue = create_venue(organization=organization, name="Big Hall", city="Warsaw")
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
                            for i in range(20)
                        ],
                    }
                ],
            }
        ],
        general_admission_zones=[],
    )
    starts_at = timezone.now() + timedelta(days=30)
    race_event = create_event(
        organization=organization,
        venue=venue,
        name="Race Night",
        starts_at=starts_at,
        ends_at=starts_at + timedelta(hours=3),
    )
    price_tier = create_price_tier(
        event=race_event, name="General", price=Money(Decimal("50.00"), "USD"), color="#c2540f"
    )
    transition_event(event=race_event, to_status=Event.Status.PUBLISHED)
    race_event = transition_event(event=race_event, to_status=Event.Status.ON_SALE)
    generate_event_inventory(event=race_event)
    seats = list(Seat.objects.filter(event_seats__event=race_event).order_by("label"))
    assign_seats_to_tier(price_tier=price_tier, seats=seats)

    now = timezone.now()
    code = create_discount_code(
        event=race_event,
        code="RACE",
        kind=DiscountCode.Kind.FIXED,
        amount_off=Decimal("5.00"),
        currency="USD",
        max_uses=1,
        valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=1),
    )

    buyers = [
        register_user(email=f"racer{i}@example.com", password="a-strong-password-1")
        for i in range(20)
    ]
    orders = []
    for b, seat in zip(buyers, seats, strict=True):
        hold = hold_seats(event=race_event, user=b, seat_ids=[seat.id])
        orders.append((b, create_order_from_hold(hold=hold, user=b)))

    results: list[str | None] = [None] * len(orders)

    def attempt(index: int, user: User, order: Order) -> None:
        close_old_connections()
        try:
            apply_discount_code(order=order, user=user, code="RACE")
            results[index] = "success"
        except ConflictError:
            results[index] = "conflict"
        finally:
            connection.close()

    threads = [
        threading.Thread(target=attempt, args=(i, b, order)) for i, (b, order) in enumerate(orders)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert results.count("success") == 1
    assert DiscountCode.objects.get(id=code.id).used_count == 1


@pytest.mark.django_db
def test_refund_order_after_event_cancellation_marks_it_refunded(
    held_seats: SeatHold, buyer: User
) -> None:
    order = create_order_from_hold(hold=held_seats, user=buyer)
    order.status = Order.Status.PAID
    order.save(update_fields=["status"])

    refunded = refund_order_after_event_cancellation(order_id=order.id)

    assert refunded is True
    assert Order.objects.get(id=order.id).status == Order.Status.REFUNDED


@pytest.mark.django_db
def test_refund_order_after_event_cancellation_is_idempotent(
    held_seats: SeatHold, buyer: User
) -> None:
    order = create_order_from_hold(hold=held_seats, user=buyer)
    order.status = Order.Status.PAID
    order.save(update_fields=["status"])

    assert refund_order_after_event_cancellation(order_id=order.id) is True
    assert refund_order_after_event_cancellation(order_id=order.id) is False


@pytest.mark.django_db
def test_refund_order_after_event_cancellation_skips_an_unpaid_order(
    held_seats: SeatHold, buyer: User
) -> None:
    order = create_order_from_hold(hold=held_seats, user=buyer)

    refunded = refund_order_after_event_cancellation(order_id=order.id)

    assert refunded is False
    assert Order.objects.get(id=order.id).status == Order.Status.PENDING


@pytest.mark.django_db
def test_expire_stale_orders_also_catches_holdless_orders_past_their_deadline(
    on_sale_event: Event, buyer: User
) -> None:
    order = Order.objects.create(
        event=on_sale_event,
        buyer=buyer,
        kind=Order.Kind.RESALE,
        currency="USD",
        subtotal_amount=Decimal("10.00"),
        discount_amount=Decimal(0),
        service_fee_amount=Decimal(0),
        total_amount=Decimal("10.00"),
        expires_at=timezone.now() - timedelta(minutes=1),
    )

    expired = expire_stale_orders()

    assert expired == 1
    assert Order.objects.get(id=order.id).status == Order.Status.EXPIRED
