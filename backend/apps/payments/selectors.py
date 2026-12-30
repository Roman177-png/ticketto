import uuid

from django.db.models import QuerySet

from apps.common.exceptions import NotFoundError
from apps.payments.models import OutboxEvent, Payment


def get_payment_for_session(*, provider_session_id: str) -> Payment | None:
    return (
        Payment.objects.filter(provider_session_id=provider_session_id)
        .select_related("order")
        .first()
    )


def get_payment_for_order(*, order_id: uuid.UUID | str) -> Payment:
    payment = Payment.objects.filter(order_id=order_id).first()
    if payment is None:
        raise NotFoundError("Payment not found.")
    return payment


def get_payment_for_order_or_none(*, order_id: uuid.UUID | str) -> Payment | None:
    return Payment.objects.filter(order_id=order_id).first()


def list_pending_outbox_events(*, limit: int = 100) -> QuerySet[OutboxEvent]:
    return OutboxEvent.objects.filter(processed_at__isnull=True).order_by("created_at")[:limit]
