from apps.analytics.selectors import list_event_ids_with_paid_primary_orders
from apps.analytics.services import recompute_daily_sales_for_event
from apps.events.selectors import get_event_by_id
from config.celery import app

_TASK_OPTIONS = {
    "acks_late": True,
    "autoretry_for": (Exception,),
    "retry_backoff": True,
    "retry_kwargs": {"max_retries": 3},
}


@app.task(name="analytics.recompute_daily_sales", **_TASK_OPTIONS)
def recompute_daily_sales_task() -> int:
    recomputed = 0
    for event_id in list_event_ids_with_paid_primary_orders():
        event = get_event_by_id(event_id=event_id)
        if event is None:
            continue
        recompute_daily_sales_for_event(event=event)
        recomputed += 1
    return recomputed
