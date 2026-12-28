from apps.payments.events import OrderPaid
from apps.tickets.tasks import issue_tickets_for_order_task


def handle_order_paid(event: OrderPaid) -> None:
    issue_tickets_for_order_task.delay(str(event.order_id))
