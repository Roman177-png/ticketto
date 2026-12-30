from django.apps import AppConfig


class ResaleConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.resale"
    label = "resale"

    def ready(self) -> None:
        from apps.common.events import register
        from apps.payments.events import OrderPaid
        from apps.resale.handlers import handle_order_paid

        register(OrderPaid, handle_order_paid)
