from apps.waitingroom.services import admit_next_batch
from config.celery import app


@app.task(name="waitingroom.admit_next_batch", acks_late=True)
def admit_next_batch_task() -> int:
    return admit_next_batch()
