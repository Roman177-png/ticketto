from django.apps import AppConfig


class PaymentsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.payments"
    label = "payments"

    def ready(self) -> None:
        from apps.common.events import register
        from apps.orders.events import OrderRefunded
        from apps.payments.handlers import handle_order_refunded

        register(OrderRefunded, handle_order_refunded)
