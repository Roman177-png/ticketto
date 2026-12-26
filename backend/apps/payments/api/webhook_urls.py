from django.urls import path

from apps.payments.api.views import StripeWebhookView

urlpatterns = [
    path("stripe/", StripeWebhookView.as_view(), name="payments-stripe-webhook"),
]
