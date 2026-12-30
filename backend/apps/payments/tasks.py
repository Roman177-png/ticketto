import uuid

from django.db import transaction
from django.utils import timezone

from apps.common.events import dispatch
from apps.payments.events import OrderPaid
from apps.payments.selectors import list_pending_outbox_events
from apps.payments.services import refund_payment_for_order
from config.celery import app

_TASK_OPTIONS = {
    "acks_late": True,
    "autoretry_for": (Exception,),
    "retry_backoff": True,
    "retry_kwargs": {"max_retries": 3},
}

_HANDLERS = {
    "order.paid": lambda payload: dispatch(OrderPaid(order_id=uuid.UUID(payload["order_id"]))),
}


@app.task(name="payments.refund_order_payment", **_TASK_OPTIONS)
def refund_order_payment_task(order_id: str) -> bool:
    return refund_payment_for_order(order_id=order_id)


@app.task(name="payments.drain_outbox", **_TASK_OPTIONS)
def drain_outbox_task() -> int:
    drained = 0
    for event in list_pending_outbox_events():
        handler = _HANDLERS.get(event.event_type)
        if handler is not None:
            handler(event.payload)
        with transaction.atomic():
            event.processed_at = timezone.now()
            event.save(update_fields=["processed_at"])
        drained += 1
    return drained
