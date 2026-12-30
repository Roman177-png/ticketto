import json

import pytest

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.common.exceptions import ConflictError
from apps.inventory.models import SeatHold
from apps.orders.models import Order
from apps.orders.services import create_order_from_hold
from apps.payments.gateway import InvalidWebhookSignatureError, fake_payment_gateway
from apps.payments.models import OutboxEvent, Payment, ProcessedWebhookEvent
from apps.payments.services import handle_webhook_event, refund_payment_for_order, start_payment


def _completed_payload(payment: Payment, event_id: str = "evt_1") -> bytes:
    return json.dumps(
        {
            "id": event_id,
            "type": "checkout.session.completed",
            "session_id": payment.provider_session_id,
        }
    ).encode()


def _expired_payload(payment: Payment, event_id: str = "evt_2") -> bytes:
    return json.dumps(
        {
            "id": event_id,
            "type": "checkout.session.expired",
            "session_id": payment.provider_session_id,
        }
    ).encode()


@pytest.mark.django_db
def test_start_payment_creates_a_pending_payment(checked_out_order: Order, buyer: User) -> None:
    payment, checkout_url = start_payment(
        order=checked_out_order,
        user=buyer,
        success_url="https://app.test/success",
        cancel_url="https://app.test/cancel",
    )

    assert payment.status == Payment.Status.PENDING
    assert payment.amount_total == checked_out_order.total_amount
    assert "fake_cs_" in checkout_url


@pytest.mark.django_db
def test_start_payment_rejects_an_order_not_awaiting_payment(
    held_seats: SeatHold, buyer: User
) -> None:
    order = create_order_from_hold(hold=held_seats, user=buyer)

    with pytest.raises(ConflictError):
        start_payment(
            order=order,
            user=buyer,
            success_url="https://app.test/s",
            cancel_url="https://app.test/c",
        )


@pytest.mark.django_db
def test_start_payment_rejects_another_users_order(checked_out_order: Order) -> None:
    other_buyer = register_user(email="other@example.com", password="a-strong-password-1")

    with pytest.raises(ConflictError):
        start_payment(
            order=checked_out_order,
            user=other_buyer,
            success_url="https://app.test/s",
            cancel_url="https://app.test/c",
        )


@pytest.mark.django_db
def test_webhook_marks_the_order_paid(checked_out_order: Order, buyer: User) -> None:
    payment, _ = start_payment(
        order=checked_out_order,
        user=buyer,
        success_url="https://app.test/s",
        cancel_url="https://app.test/c",
    )

    handle_webhook_event(payload=_completed_payload(payment), signature="valid")

    payment.refresh_from_db()
    checked_out_order.refresh_from_db()
    assert payment.status == Payment.Status.SUCCEEDED
    assert checked_out_order.status == Order.Status.PAID
    assert OutboxEvent.objects.filter(
        event_type="order.paid", payload={"order_id": str(checked_out_order.id)}
    ).exists()


@pytest.mark.django_db
def test_webhook_is_idempotent_across_repeated_deliveries(
    checked_out_order: Order, buyer: User
) -> None:
    payment, _ = start_payment(
        order=checked_out_order,
        user=buyer,
        success_url="https://app.test/s",
        cancel_url="https://app.test/c",
    )
    payload = _completed_payload(payment)

    for _ in range(3):
        handle_webhook_event(payload=payload, signature="valid")

    assert ProcessedWebhookEvent.objects.filter(provider_event_id="evt_1").count() == 1
    assert OutboxEvent.objects.filter(event_type="order.paid").count() == 1
    payment.refresh_from_db()
    assert payment.status == Payment.Status.SUCCEEDED


@pytest.mark.django_db(transaction=True)
def test_payment_confirmed_after_the_hold_expired_is_refunded_automatically(
    checked_out_order: Order, buyer: User
) -> None:
    payment, _ = start_payment(
        order=checked_out_order,
        user=buyer,
        success_url="https://app.test/s",
        cancel_url="https://app.test/c",
    )
    # Simulate the Day-13 sweep catching the order before Stripe's webhook arrives.
    Order.objects.filter(id=checked_out_order.id).update(status=Order.Status.EXPIRED)

    handle_webhook_event(payload=_completed_payload(payment), signature="valid")

    payment.refresh_from_db()
    assert payment.status == Payment.Status.REFUNDED
    assert payment.provider_session_id in fake_payment_gateway.refunded_session_ids
    assert Order.objects.get(id=checked_out_order.id).status == Order.Status.EXPIRED
    assert not OutboxEvent.objects.filter(event_type="order.paid").exists()


@pytest.mark.django_db
def test_refund_payment_for_order_calls_the_gateway_and_marks_it_refunded(
    checked_out_order: Order, buyer: User
) -> None:
    payment, _ = start_payment(
        order=checked_out_order,
        user=buyer,
        success_url="https://app.test/s",
        cancel_url="https://app.test/c",
    )
    handle_webhook_event(payload=_completed_payload(payment), signature="valid")

    refunded = refund_payment_for_order(order_id=checked_out_order.id)

    payment.refresh_from_db()
    assert refunded is True
    assert payment.status == Payment.Status.REFUNDED
    assert payment.provider_session_id in fake_payment_gateway.refunded_session_ids


@pytest.mark.django_db
def test_refund_payment_for_order_is_idempotent(checked_out_order: Order, buyer: User) -> None:
    payment, _ = start_payment(
        order=checked_out_order,
        user=buyer,
        success_url="https://app.test/s",
        cancel_url="https://app.test/c",
    )
    handle_webhook_event(payload=_completed_payload(payment), signature="valid")

    assert refund_payment_for_order(order_id=checked_out_order.id) is True
    assert refund_payment_for_order(order_id=checked_out_order.id) is False
    assert len(fake_payment_gateway.refunded_session_ids) == 1


@pytest.mark.django_db
def test_refund_payment_for_order_with_no_payment_is_a_no_op(checked_out_order: Order) -> None:
    refunded = refund_payment_for_order(order_id=checked_out_order.id)

    assert refunded is False


@pytest.mark.django_db
def test_expired_checkout_session_marks_the_payment_failed(
    checked_out_order: Order, buyer: User
) -> None:
    payment, _ = start_payment(
        order=checked_out_order,
        user=buyer,
        success_url="https://app.test/s",
        cancel_url="https://app.test/c",
    )

    handle_webhook_event(payload=_expired_payload(payment), signature="valid")

    payment.refresh_from_db()
    assert payment.status == Payment.Status.FAILED


@pytest.mark.django_db
def test_invalid_signature_is_rejected() -> None:
    with pytest.raises(InvalidWebhookSignatureError):
        handle_webhook_event(payload=b'{"id": "x"}', signature="invalid")
