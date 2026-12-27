import uuid
from typing import cast

from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.common.idempotency import idempotent
from apps.orders.selectors import get_order_for_buyer
from apps.payments.api.serializers import CheckoutSessionSerializer
from apps.payments.gateway import InvalidWebhookSignatureError
from apps.payments.services import handle_webhook_event, start_payment


class CheckoutSessionCreateView(APIView):
    @extend_schema(
        operation_id="orders_create_checkout_session",
        request=None,
        responses={201: CheckoutSessionSerializer},
    )
    @idempotent
    def post(self, request: Request, order_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        order = get_order_for_buyer(order_id=order_id, buyer=user)

        frontend_url = settings.FRONTEND_URL
        success_url = f"{frontend_url}/orders/{order.id}/success?session_id={{CHECKOUT_SESSION_ID}}"
        cancel_url = f"{frontend_url}/orders/{order.id}/cancel"
        _payment, checkout_url = start_payment(
            order=order, user=user, success_url=success_url, cancel_url=cancel_url
        )
        return Response({"checkout_url": checkout_url}, status=status.HTTP_201_CREATED)


class StripeWebhookView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(operation_id="payments_stripe_webhook", request=None, responses={200: None})
    def post(self, request: Request) -> Response:
        signature = request.headers.get("Stripe-Signature", "")
        try:
            handle_webhook_event(payload=request.body, signature=signature)
        except InvalidWebhookSignatureError:
            return Response(status=status.HTTP_400_BAD_REQUEST)
        return Response(status=status.HTTP_200_OK)
