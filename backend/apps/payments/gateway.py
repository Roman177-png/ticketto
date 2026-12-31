import json
import uuid
from dataclasses import dataclass, field
from decimal import Decimal
from typing import TYPE_CHECKING, Protocol

from django.conf import settings

from apps.orders.models import Order

if TYPE_CHECKING:
    from apps.organizations.models import Organization

# Stripe Checkout supports BLIK and Przelewy24 only when the session currency is PLN;
# card stays available for everyone else. This platform targets the Polish market only,
# so the three are offered together rather than branching on currency.
PL_PAYMENT_METHOD_TYPES = ["card", "blik", "p24"]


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


@dataclass(frozen=True, slots=True)
class AccountStatus:
    charges_enabled: bool
    payouts_enabled: bool


@dataclass(frozen=True, slots=True)
class Balance:
    available_amount: Decimal
    pending_amount: Decimal
    currency: str


class PaymentGateway(Protocol):
    def create_checkout_session(
        self, *, order: Order, success_url: str, cancel_url: str
    ) -> CheckoutSession: ...

    def construct_webhook_event(self, *, payload: bytes, signature: str) -> WebhookEvent: ...

    def refund_payment(self, *, provider_session_id: str) -> None: ...

    def get_processor_fee(self, *, provider_session_id: str) -> Decimal | None: ...

    def create_connect_account(self, *, organization: "Organization") -> str: ...

    def create_account_link(
        self, *, stripe_account_id: str, return_url: str, refresh_url: str
    ) -> str: ...

    def get_account_status(self, *, stripe_account_id: str) -> AccountStatus: ...

    def get_balance(self, *, stripe_account_id: str) -> Balance: ...


class StripeCheckoutGateway:
    """Stripe Checkout in test mode: one Checkout Session per order, confirmed
    asynchronously through the webhook rather than a synchronous PaymentIntent poll.

    Money flows as a destination charge: the buyer is charged ticket price + service
    fee, the service fee is kept on the platform account as `application_fee_amount`,
    and the rest is transferred straight to the organizer's connected account."""

    def _client(self):  # type: ignore[no-untyped-def]
        import stripe

        stripe.api_key = settings.STRIPE_SECRET_KEY
        return stripe

    def create_checkout_session(
        self, *, order: Order, success_url: str, cancel_url: str
    ) -> CheckoutSession:
        stripe = self._client()
        organization = order.event.organization

        session_kwargs: dict = {
            "mode": "payment",
            "payment_method_types": PL_PAYMENT_METHOD_TYPES,
            "line_items": [
                {
                    "price_data": {
                        "currency": order.currency.lower(),
                        "product_data": {"name": f"Order {order.id}"},
                        "unit_amount": int(order.total_amount * 100),
                    },
                    "quantity": 1,
                }
            ],
            "success_url": success_url,
            "cancel_url": cancel_url,
            "client_reference_id": str(order.id),
            "metadata": {"order_id": str(order.id)},
        }
        if organization.stripe_account_id and organization.charges_enabled:
            session_kwargs["payment_intent_data"] = {
                "application_fee_amount": int(order.service_fee_amount * 100),
                "transfer_data": {"destination": organization.stripe_account_id},
            }

        session = stripe.checkout.Session.create(**session_kwargs)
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
        stripe.Refund.create(payment_intent=session.payment_intent, refund_application_fee=True)

    def get_processor_fee(self, *, provider_session_id: str) -> Decimal | None:
        stripe = self._client()
        session = stripe.checkout.Session.retrieve(provider_session_id)
        intent = stripe.PaymentIntent.retrieve(
            session.payment_intent, expand=["latest_charge.balance_transaction"]
        )
        charge = intent.latest_charge
        if charge is None or charge.balance_transaction is None:
            return None
        return Decimal(charge.balance_transaction.fee) / Decimal(100)

    def create_connect_account(self, *, organization: "Organization") -> str:
        stripe = self._client()
        account = stripe.Account.create(
            type="express",
            country="PL",
            business_profile={"name": organization.name},
            metadata={"organization_id": str(organization.id)},
        )
        return account.id

    def create_account_link(
        self, *, stripe_account_id: str, return_url: str, refresh_url: str
    ) -> str:
        stripe = self._client()
        link = stripe.AccountLink.create(
            account=stripe_account_id,
            return_url=return_url,
            refresh_url=refresh_url,
            type="account_onboarding",
        )
        return link.url

    def get_account_status(self, *, stripe_account_id: str) -> AccountStatus:
        stripe = self._client()
        account = stripe.Account.retrieve(stripe_account_id)
        return AccountStatus(
            charges_enabled=bool(account.charges_enabled),
            payouts_enabled=bool(account.payouts_enabled),
        )

    def get_balance(self, *, stripe_account_id: str) -> Balance:
        stripe = self._client()
        balance = stripe.Balance.retrieve(stripe_account=stripe_account_id)
        available = balance.available[0] if balance.available else None
        pending = balance.pending[0] if balance.pending else None
        return Balance(
            available_amount=Decimal(available.amount) / Decimal(100) if available else Decimal(0),
            pending_amount=Decimal(pending.amount) / Decimal(100) if pending else Decimal(0),
            currency=(available.currency if available else "pln").upper(),
        )


@dataclass
class FakePaymentGateway:
    """In-memory stand-in used in tests and in demo mode (no Stripe keys needed).
    Webhook payloads are plain JSON, signed with nothing: construct_webhook_event
    only rejects a payload carrying the sentinel signature "invalid". A connected
    account starts disabled, same as a real Express account before onboarding, so
    tests can exercise the "not ready to accept payments" gate explicitly."""

    sessions: dict[str, uuid.UUID] = field(default_factory=dict)
    refunded_session_ids: list[str] = field(default_factory=list)
    account_statuses: dict[str, AccountStatus] = field(default_factory=dict)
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

    def get_processor_fee(self, *, provider_session_id: str) -> Decimal | None:
        return Decimal("1.20")

    def create_connect_account(self, *, organization: "Organization") -> str:
        self._counter += 1
        account_id = f"fake_acct_{self._counter}"
        self.account_statuses[account_id] = AccountStatus(
            charges_enabled=False, payouts_enabled=False
        )
        return account_id

    def create_account_link(
        self, *, stripe_account_id: str, return_url: str, refresh_url: str
    ) -> str:
        return f"{return_url}&fake_onboarding_for={stripe_account_id}"

    def get_account_status(self, *, stripe_account_id: str) -> AccountStatus:
        return self.account_statuses.get(
            stripe_account_id, AccountStatus(charges_enabled=False, payouts_enabled=False)
        )

    def get_balance(self, *, stripe_account_id: str) -> Balance:
        return Balance(
            available_amount=Decimal("0.00"), pending_amount=Decimal("0.00"), currency="PLN"
        )

    def reset(self) -> None:
        self.sessions.clear()
        self.refunded_session_ids.clear()
        self.account_statuses.clear()
        self._counter = 0


fake_payment_gateway = FakePaymentGateway()


def get_payment_gateway() -> PaymentGateway:
    if settings.PAYMENT_GATEWAY_BACKEND == "fake":
        return fake_payment_gateway
    return StripeCheckoutGateway()
