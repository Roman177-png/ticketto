from django.urls import path

from apps.payments.api.views import CheckoutSessionCreateView

urlpatterns = [
    path("", CheckoutSessionCreateView.as_view(), name="payments-checkout-session-create"),
]
