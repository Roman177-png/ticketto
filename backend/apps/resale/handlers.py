from apps.orders.models import Order
from apps.orders.selectors import get_order_by_id
from apps.payments.events import OrderPaid


def handle_order_paid(event: OrderPaid) -> None:
    order = get_order_by_id(order_id=event.order_id)
    if order is None or order.kind != Order.Kind.RESALE:
        return

    from apps.resale.tasks import fulfill_resale_purchase_task

    fulfill_resale_purchase_task.delay(str(event.order_id))
