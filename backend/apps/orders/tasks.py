from apps.orders.services import expire_stale_orders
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
