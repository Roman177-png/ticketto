import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class OrderPaid:
    """Drained from the outbox by a Celery worker, not dispatched in-request — ticket
    issuance (a later day) can be slow or momentarily unavailable without blocking the
    webhook response Stripe is waiting on."""

    order_id: uuid.UUID
