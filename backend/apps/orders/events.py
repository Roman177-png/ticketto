import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class OrderRefunded:
    """An order was marked refunded following an event cancellation — tickets and
    the actual payment-gateway refund are handled by whoever cares, via this."""

    order_id: uuid.UUID
