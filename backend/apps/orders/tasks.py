from apps.orders.selectors import list_paid_order_ids_for_event
from apps.orders.services import expire_stale_orders, refund_order_after_event_cancellation
from config.celery import app

_TASK_OPTIONS = {
    "acks_late": True,
    "autoretry_for": (Exception,),
    "retry_backoff": True,
    "retry_kwargs": {"max_retries": 3},
}


@app.task(name="orders.expire_stale_orders", **_TASK_OPTIONS)
def expire_stale_orders_task() -> int:
    return expire_stale_orders()


@app.task(name="orders.refund_orders_for_cancelled_event", **_TASK_OPTIONS)
def refund_orders_for_cancelled_event_task(event_id: str) -> int:
    """The batching step: fan out one small, independently-retryable task per
    order rather than refunding all of them in a single long-running task that
    would have to restart from scratch on any failure."""
    order_ids = list_paid_order_ids_for_event(event_id=event_id)
    for order_id in order_ids:
        refund_single_order_task.delay(str(order_id))
    return len(order_ids)


@app.task(name="orders.refund_single_order", **_TASK_OPTIONS)
def refund_single_order_task(order_id: str) -> bool:
    return refund_order_after_event_cancellation(order_id=order_id)
