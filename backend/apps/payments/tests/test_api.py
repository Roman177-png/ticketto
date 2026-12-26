import json

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.orders.models import Order
from apps.payments.models import OutboxEvent, Payment


def _client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
def test_create_checkout_session_requires_authentication(checked_out_order: Order) -> None:
    response = APIClient().post(f"/api/orders/{checked_out_order.id}/payment-session/")

    assert response.status_code == 401


@pytest.mark.django_db
def test_create_checkout_session_returns_a_checkout_url(
    checked_out_order: Order, buyer: User
) -> None:
    response = _client_for(buyer).post(f"/api/orders/{checked_out_order.id}/payment-session/")

    assert response.status_code == 201
    assert "checkout_url" in response.data
    assert Payment.objects.filter(order=checked_out_order).exists()


@pytest.mark.django_db
def test_create_checkout_session_is_idempotent(checked_out_order: Order, buyer: User) -> None:
    client = _client_for(buyer)
    headers = {"Idempotency-Key": "checkout-1"}

    first = client.post(f"/api/orders/{checked_out_order.id}/payment-session/", headers=headers)
    second = client.post(f"/api/orders/{checked_out_order.id}/payment-session/", headers=headers)

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.data == second.data
    assert Payment.objects.filter(order=checked_out_order).count() == 1


@pytest.mark.django_db
def test_webhook_endpoint_marks_the_order_paid(checked_out_order: Order, buyer: User) -> None:
    client = _client_for(buyer)
    client.post(f"/api/orders/{checked_out_order.id}/payment-session/")
    payment = Payment.objects.get(order=checked_out_order)
    payload = json.dumps(
        {
            "id": "evt_api_1",
            "type": "checkout.session.completed",
            "session_id": payment.provider_session_id,
        }
    ).encode()

    response = APIClient().post(
        "/api/payments/webhooks/stripe/",
        data=payload,
        content_type="application/json",
        headers={"Stripe-Signature": "valid"},
    )

    assert response.status_code == 200
    checked_out_order.refresh_from_db()
    assert checked_out_order.status == Order.Status.PAID


@pytest.mark.django_db
def test_webhook_endpoint_sent_three_times_has_one_effect(
    checked_out_order: Order, buyer: User
) -> None:
    client = _client_for(buyer)
    client.post(f"/api/orders/{checked_out_order.id}/payment-session/")
    payment = Payment.objects.get(order=checked_out_order)
    payload = json.dumps(
        {
            "id": "evt_api_2",
            "type": "checkout.session.completed",
            "session_id": payment.provider_session_id,
        }
    ).encode()

    for _ in range(3):
        response = APIClient().post(
            "/api/payments/webhooks/stripe/",
            data=payload,
            content_type="application/json",
            headers={"Stripe-Signature": "valid"},
        )
        assert response.status_code == 200

    assert OutboxEvent.objects.filter(event_type="order.paid").count() == 1


@pytest.mark.django_db
def test_webhook_endpoint_rejects_an_invalid_signature() -> None:
    response = APIClient().post(
        "/api/payments/webhooks/stripe/",
        data=b'{"id": "x"}',
        content_type="application/json",
        headers={"Stripe-Signature": "invalid"},
    )

    assert response.status_code == 400
