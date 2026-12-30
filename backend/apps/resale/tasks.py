from apps.resale.services import fulfill_resale_purchase, release_stale_listings
from config.celery import app

_TASK_OPTIONS = {
    "acks_late": True,
    "autoretry_for": (Exception,),
    "retry_backoff": True,
    "retry_kwargs": {"max_retries": 3},
}


@app.task(name="resale.fulfill_purchase", **_TASK_OPTIONS)
def fulfill_resale_purchase_task(order_id: str) -> bool:
    return fulfill_resale_purchase(order_id=order_id)


@app.task(name="resale.release_stale_listings", **_TASK_OPTIONS)
def release_stale_listings_task() -> int:
    return release_stale_listings()
