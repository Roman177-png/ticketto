from apps.events.selectors import get_event_by_id
from apps.inventory.services import (
    generate_event_inventory,
    release_expired_general_admission_holds,
    release_expired_holds,
)
from config.celery import app

_TASK_OPTIONS = {
    "acks_late": True,
    "autoretry_for": (Exception,),
    "retry_backoff": True,
    "retry_kwargs": {"max_retries": 3},
}


@app.task(name="inventory.generate_event_inventory", **_TASK_OPTIONS)
def generate_event_inventory_task(event_id: str) -> None:
    event = get_event_by_id(event_id=event_id)
    if event is None:
        return

    generate_event_inventory(event=event)


@app.task(name="inventory.release_expired_holds", **_TASK_OPTIONS)
def release_expired_holds_task() -> int:
    return release_expired_holds() + release_expired_general_admission_holds()
