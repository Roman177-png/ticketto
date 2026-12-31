import uuid

from django.db import IntegrityError, transaction

from apps.accounts.models import User
from apps.common.exceptions import ConflictError
from apps.orders.models import Order
from apps.payments.gateway import WebhookEvent, get_payment_gateway
from apps.payments.models import OutboxEvent, Payment, ProcessedWebhookEvent
from apps.payments.selectors import get_payment_for_order_or_none

CHECKOUT_COMPLETED = "checkout.session.completed"
CHECKOUT_EXPIRED = "checkout.session.expired"
ACCOUNT_UPDATED = "account.updated"


def start_payment(
    *, order: Order, user: User, success_url: str, cancel_url: str
) -> tuple[Payment, str]:
    if order.buyer_id != user.id:
        raise ConflictError("This order does not belong to you.")
    if order.status != Order.Status.AWAITING_PAYMENT:
        raise ConflictError("This order is not awaiting payment.")
    if Payment.objects.filter(order=order).exists():
        raise ConflictError("A payment has already been started for this order.")

    session = get_payment_gateway().create_checkout_session(
        order=order, success_url=success_url, cancel_url=cancel_url
    )
    payment = Payment.objects.create(
        order=order,
        provider_session_id=session.provider_session_id,
        amount_total=order.total_amount,
        currency=order.currency,
    )
    return payment, session.checkout_url


def _record_webhook_event_once(*, event: WebhookEvent) -> bool:
    """Returns True the first time this event id is seen, False on a replay. A nested
    atomic block turns the UniqueConstraint violation into a savepoint rollback instead
    of poisoning the caller's outer transaction."""
    try:
        with transaction.atomic():
            ProcessedWebhookEvent.objects.create(
                provider="stripe", provider_event_id=event.provider_event_id
            )
    except IntegrityError:
        return False
    return True


def handle_webhook_event(*, payload: bytes, signature: str) -> None:
    event = get_payment_gateway().construct_webhook_event(payload=payload, signature=signature)

    if not _record_webhook_event_once(event=event):
        return

    if event.kind == CHECKOUT_COMPLETED:
        _handle_checkout_completed(provider_session_id=event.provider_session_id)
    elif event.kind == CHECKOUT_EXPIRED:
        _handle_checkout_expired(provider_session_id=event.provider_session_id)
    elif event.kind == ACCOUNT_UPDATED:
        _handle_account_updated(stripe_account_id=event.provider_session_id)


def _handle_checkout_completed(*, provider_session_id: str) -> None:
    needs_refund = False
    with transaction.atomic():
        payment = (
            Payment.objects.select_for_update(of=("self",))
            .select_related("order")
            .filter(provider_session_id=provider_session_id)
            .first()
        )
        if payment is None or payment.status != Payment.Status.PENDING:
            return

        order = Order.objects.select_for_update(of=("self",)).get(id=payment.order_id)
        if order.status != Order.Status.AWAITING_PAYMENT:
            # Stripe confirmed the charge, but the hold behind this order is gone
            # (expired or cancelled) — there is nothing left to deliver, so the
            # money goes straight back instead of marking the order paid.
            needs_refund = True
            payment.status = Payment.Status.REFUNDED
            payment.save(update_fields=["status"])
        else:
            payment.status = Payment.Status.SUCCEEDED
            payment.save(update_fields=["status"])
            order.status = Order.Status.PAID
            order.save(update_fields=["status"])
            OutboxEvent.objects.create(event_type="order.paid", payload={"order_id": str(order.id)})

    if needs_refund:
        transaction.on_commit(
            lambda: get_payment_gateway().refund_payment(provider_session_id=provider_session_id)
        )
    elif payment is not None and payment.status == Payment.Status.SUCCEEDED:
        transaction.on_commit(lambda: _record_processor_fee(payment_id=payment.id))


def _record_processor_fee(*, payment_id: uuid.UUID) -> None:
    payment = Payment.objects.select_related("order").get(id=payment_id)
    processor_fee = get_payment_gateway().get_processor_fee(
        provider_session_id=payment.provider_session_id
    )
    if processor_fee is None:
        return
    payment.processor_fee_amount = processor_fee
    payment.margin_amount = payment.order.service_fee_amount - processor_fee
    payment.save(update_fields=["processor_fee_amount", "margin_amount"])


def _handle_account_updated(*, stripe_account_id: str) -> None:
    from apps.organizations.selectors import get_organization_by_stripe_account_id
    from apps.organizations.services import sync_connect_status

    organization = get_organization_by_stripe_account_id(stripe_account_id=stripe_account_id)
    if organization is not None:
        sync_connect_status(organization=organization)


def refund_payment_for_order(*, order_id: uuid.UUID | str) -> bool:
    """Idempotent: called from a retried Celery task, so a payment that's already
    refunded (or was never captured) is a no-op rather than a second gateway call."""
    payment = get_payment_for_order_or_none(order_id=order_id)
    if payment is None or payment.status != Payment.Status.SUCCEEDED:
        return False

    get_payment_gateway().refund_payment(provider_session_id=payment.provider_session_id)

    payment.status = Payment.Status.REFUNDED
    payment.save(update_fields=["status"])
    return True


def _handle_checkout_expired(*, provider_session_id: str) -> None:
    Payment.objects.filter(
        provider_session_id=provider_session_id, status=Payment.Status.PENDING
    ).update(status=Payment.Status.FAILED)
