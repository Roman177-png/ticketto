import uuid
from typing import cast

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.audit.services import record_action
from apps.common.idempotency import idempotent
from apps.events.selectors import get_event_for_organization
from apps.inventory.selectors import (
    get_general_admission_hold_for_user_by_id,
    get_seat_hold_for_user_by_id,
)
from apps.orders.api.serializers import (
    CancellationRefundReportSerializer,
    DiscountApplySerializer,
    DiscountCodeCreateSerializer,
    DiscountCodeSerializer,
    OrderCreateSerializer,
    OrderSerializer,
)
from apps.orders.selectors import (
    get_cancellation_refund_report,
    get_order_for_buyer,
    list_orders_for_buyer,
)
from apps.orders.services import (
    apply_discount_code,
    cancel_order,
    checkout_order,
    create_discount_code,
    create_order_from_general_admission_hold,
    create_order_from_hold,
)
from apps.organizations.selectors import get_organization_for_user
from apps.organizations.services import require_managing_role


class OrderListCreateView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "orders-create"

    @extend_schema(operation_id="orders_list", responses={200: OrderSerializer(many=True)})
    def get(self, request: Request) -> Response:
        user = cast(User, request.user)
        orders = list_orders_for_buyer(buyer=user)
        return Response(OrderSerializer(orders, many=True).data)

    @extend_schema(
        operation_id="orders_create",
        request=OrderCreateSerializer,
        responses={201: OrderSerializer},
    )
    @idempotent
    def post(self, request: Request) -> Response:
        user = cast(User, request.user)
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if data["hold_id"]:
            hold = get_seat_hold_for_user_by_id(hold_id=data["hold_id"], user=user)
            order = create_order_from_hold(hold=hold, user=user)
        else:
            ga_hold = get_general_admission_hold_for_user_by_id(
                hold_id=data["ga_hold_id"], user=user
            )
            order = create_order_from_general_admission_hold(hold=ga_hold, user=user)
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class OrderDetailView(APIView):
    @extend_schema(operation_id="orders_retrieve", responses={200: OrderSerializer})
    def get(self, request: Request, order_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        order = get_order_for_buyer(order_id=order_id, buyer=user)
        return Response(OrderSerializer(order).data)


class OrderDiscountView(APIView):
    @extend_schema(
        operation_id="orders_apply_discount",
        request=DiscountApplySerializer,
        responses={200: OrderSerializer},
    )
    def post(self, request: Request, order_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        order = get_order_for_buyer(order_id=order_id, buyer=user)

        serializer = DiscountApplySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order = apply_discount_code(order=order, user=user, code=serializer.validated_data["code"])
        return Response(OrderSerializer(order).data)


class OrderCheckoutView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "orders-checkout"

    @extend_schema(operation_id="orders_checkout", request=None, responses={200: OrderSerializer})
    @idempotent
    def post(self, request: Request, order_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        order = get_order_for_buyer(order_id=order_id, buyer=user)
        order = checkout_order(order=order, user=user)
        return Response(OrderSerializer(order).data)


class OrderCancelView(APIView):
    @extend_schema(operation_id="orders_cancel", request=None, responses={200: OrderSerializer})
    def post(self, request: Request, order_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        order = get_order_for_buyer(order_id=order_id, buyer=user)
        order = cancel_order(order=order, user=user)
        return Response(OrderSerializer(order).data)


class DiscountCodeListCreateView(APIView):
    @extend_schema(
        operation_id="organizations_discount_codes_create",
        request=DiscountCodeCreateSerializer,
        responses={201: DiscountCodeSerializer},
    )
    def post(self, request: Request, organization_id: uuid.UUID, event_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        require_managing_role(organization=organization, user=user)
        event = get_event_for_organization(organization=organization, event_id=event_id)

        serializer = DiscountCodeCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        discount_code = create_discount_code(
            event=event,
            code=data["code"],
            kind=data["kind"],
            percent_off=data["percent_off"],
            amount_off=data["amount_off"],
            currency=data["currency"],
            max_uses=data["max_uses"],
            valid_from=data["valid_from"],
            valid_until=data["valid_until"],
        )
        record_action(
            organization=organization,
            actor=user,
            action="discount_code.created",
            target_type="discount_code",
            target_id=str(discount_code.id),
            metadata={"code": discount_code.code, "event_id": str(event.id)},
        )
        return Response(DiscountCodeSerializer(discount_code).data, status=status.HTTP_201_CREATED)


class EventCancellationReportView(APIView):
    @extend_schema(
        operation_id="organizations_events_cancellation_report_retrieve",
        responses={200: CancellationRefundReportSerializer},
    )
    def get(self, request: Request, organization_id: uuid.UUID, event_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        require_managing_role(organization=organization, user=user)
        event = get_event_for_organization(organization=organization, event_id=event_id)

        report = get_cancellation_refund_report(event_id=event.id)
        return Response(CancellationRefundReportSerializer(report).data)
