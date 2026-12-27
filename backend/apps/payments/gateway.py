import json
import uuid
from dataclasses import dataclass, field
from typing import Protocol

from django.conf import settings

from apps.orders.models import Order


class PaymentGatewayError(Exception):
    pass


class InvalidWebhookSignatureError(PaymentGatewayError):
    pass


@dataclass(frozen=True, slots=True)
class CheckoutSession:
    provider_session_id: str
    checkout_url: str


@dataclass(frozen=True, slots=True)
class WebhookEvent:
    provider_event_id: str
    kind: str
    provider_session_id: str


class PaymentGateway(Protocol):
    def create_checkout_session(
        self, *, order: Order, success_url: str, cancel_url: str
    ) -> CheckoutSession: ...

    def construct_webhook_event(self, *, payload: bytes, signature: str) -> WebhookEvent: ...

    def refund_payment(self, *, provider_session_id: str) -> None: ...


class StripeCheckoutGateway:
    """Stripe Checkout in test mode: one Checkout Session per order, confirmed
    asynchronously through the webhook rather than a synchronous PaymentIntent poll."""

    def _client(self):  # type: ignore[no-untyped-def]
        import stripe

        stripe.api_key = settings.STRIPE_SECRET_KEY
        return stripe

    def create_checkout_session(
        self, *, order: Order, success_url: str, cancel_url: str
    ) -> CheckoutSession:
        stripe = self._client()
        session = stripe.checkout.Session.create(
            mode="payment",
            line_items=[
                {
                    "price_data": {
                        "currency": order.currency.lower(),
                        "product_data": {"name": f"Order {order.id}"},
                        "unit_amount": int(order.total_amount * 100),
                    },
                    "quantity": 1,
                }
            ],
            success_url=success_url,
            cancel_url=cancel_url,
            client_reference_id=str(order.id),
            metadata={"order_id": str(order.id)},
        )
        return CheckoutSession(provider_session_id=session.id, checkout_url=session.url)

    def construct_webhook_event(self, *, payload: bytes, signature: str) -> WebhookEvent:
        stripe = self._client()
        try:
            event = stripe.Webhook.construct_event(
                payload, signature, settings.STRIPE_WEBHOOK_SECRET
            )
        except (ValueError, stripe.error.SignatureVerificationError) as exc:
            raise InvalidWebhookSignatureError(str(exc)) from exc

        session = event["data"]["object"]
        return WebhookEvent(
            provider_event_id=event["id"],
            kind=event["type"],
            provider_session_id=session["id"],
        )

    def refund_payment(self, *, provider_session_id: str) -> None:
        stripe = self._client()
        session = stripe.checkout.Session.retrieve(provider_session_id)
        stripe.Refund.create(payment_intent=session.payment_intent)


@dataclass
class FakePaymentGateway:
    """In-memory stand-in used in tests and in demo mode (no Stripe keys needed).
    Webhook payloads are plain JSON, signed with nothing: construct_webhook_event
    only rejects a payload carrying the sentinel signature "invalid"."""

    sessions: dict[str, uuid.UUID] = field(default_factory=dict)
    refunded_session_ids: list[str] = field(default_factory=list)
    _counter: int = 0

    def create_checkout_session(
        self, *, order: Order, success_url: str, cancel_url: str
    ) -> CheckoutSession:
        self._counter += 1
        session_id = f"fake_cs_{self._counter}"
        self.sessions[session_id] = order.id
        return CheckoutSession(
            provider_session_id=session_id, checkout_url=f"{success_url}&session_id={session_id}"
        )

    def construct_webhook_event(self, *, payload: bytes, signature: str) -> WebhookEvent:
        if signature == "invalid":
            raise InvalidWebhookSignatureError("invalid signature")
        data = json.loads(payload)
        return WebhookEvent(
            provider_event_id=data["id"],
            kind=data["type"],
            provider_session_id=data["session_id"],
        )

    def refund_payment(self, *, provider_session_id: str) -> None:
        self.refunded_session_ids.append(provider_session_id)

    def reset(self) -> None:
        self.sessions.clear()
        self.refunded_session_ids.clear()
        self._counter = 0


fake_payment_gateway = FakePaymentGateway()


def get_payment_gateway() -> PaymentGateway:
    if settings.PAYMENT_GATEWAY_BACKEND == "fake":
        return fake_payment_gateway
    return StripeCheckoutGateway()
