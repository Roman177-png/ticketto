from apps.events.events import EventCancelled


def handle_event_cancelled(event: EventCancelled) -> None:
    from apps.orders.tasks import refund_orders_for_cancelled_event_task

    refund_orders_for_cancelled_event_task.delay(str(event.event_id))
