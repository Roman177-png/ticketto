from apps.orders.events import OrderRefunded


def handle_order_refunded(event: OrderRefunded) -> None:
    from apps.payments.tasks import refund_order_payment_task

    refund_order_payment_task.delay(str(event.order_id))
