from apps.orders.events import OrderRefunded
from apps.orders.models import Order
from apps.orders.selectors import get_order_by_id
from apps.payments.events import OrderPaid
from apps.tickets.services import revoke_tickets_for_order
from apps.tickets.tasks import issue_tickets_for_order_task


def handle_order_paid(event: OrderPaid) -> None:
    order = get_order_by_id(order_id=event.order_id)
    if order is not None and order.kind == Order.Kind.RESALE:
        # A resale purchase transfers the existing ticket instead of minting a
        # new one for the same seat — apps.resale handles its own OrderPaid.
        return
    issue_tickets_for_order_task.delay(str(event.order_id))


def handle_order_refunded(event: OrderRefunded) -> None:
    revoke_tickets_for_order(order_id=event.order_id)
