import uuid
from typing import cast

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.events.selectors import get_public_event, get_ticket_type_for_event
from apps.inventory.api.serializers import (
    GeneralAdmissionHoldCreateSerializer,
    GeneralAdmissionHoldSerializer,
    HoldCreateSerializer,
    SeatHoldSerializer,
)
from apps.inventory.models import SeatHold
from apps.inventory.selectors import (
    get_general_admission_hold_for_user,
    get_seat_hold_for_user,
    list_seat_ids_for_hold,
)
from apps.inventory.services import (
    extend_general_admission_hold,
    extend_hold,
    hold_general_admission,
    hold_seats,
    release_general_admission_hold,
    release_hold,
)
from apps.waitingroom.services import require_access


def _serialize_hold(hold: SeatHold) -> dict:
    hold.seat_ids = list_seat_ids_for_hold(hold=hold)  # type: ignore[attr-defined]
    return SeatHoldSerializer(hold).data


class SeatHoldListCreateView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "inventory-hold-create"

    @extend_schema(
        operation_id="events_seat_holds_create",
        request=HoldCreateSerializer,
        responses={201: SeatHoldSerializer},
    )
    def post(self, request: Request, event_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        event = get_public_event(event_id=event_id)

        serializer = HoldCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        require_access(event=event, user=user, token=serializer.validated_data["access_token"])

        hold = hold_seats(event=event, user=user, seat_ids=serializer.validated_data["seat_ids"])
        return Response(_serialize_hold(hold), status=status.HTTP_201_CREATED)


class SeatHoldDetailView(APIView):
    @extend_schema(operation_id="events_seat_holds_retrieve", responses={200: SeatHoldSerializer})
    def get(self, request: Request, event_id: uuid.UUID, hold_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        event = get_public_event(event_id=event_id)
        hold = get_seat_hold_for_user(event=event, hold_id=hold_id, user=user)
        return Response(_serialize_hold(hold))

    @extend_schema(
        operation_id="events_seat_holds_extend", request=None, responses={200: SeatHoldSerializer}
    )
    def patch(self, request: Request, event_id: uuid.UUID, hold_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        event = get_public_event(event_id=event_id)
        hold = get_seat_hold_for_user(event=event, hold_id=hold_id, user=user)
        hold = extend_hold(hold=hold, user=user)
        return Response(_serialize_hold(hold))

    @extend_schema(operation_id="events_seat_holds_release", responses={204: None})
    def delete(self, request: Request, event_id: uuid.UUID, hold_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        event = get_public_event(event_id=event_id)
        hold = get_seat_hold_for_user(event=event, hold_id=hold_id, user=user)
        release_hold(hold=hold, user=user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class GeneralAdmissionHoldListCreateView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "inventory-hold-create"

    @extend_schema(
        operation_id="events_ga_holds_create",
        request=GeneralAdmissionHoldCreateSerializer,
        responses={201: GeneralAdmissionHoldSerializer},
    )
    def post(self, request: Request, event_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        event = get_public_event(event_id=event_id)

        serializer = GeneralAdmissionHoldCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        require_access(event=event, user=user, token=data["access_token"])
        ticket_type = get_ticket_type_for_event(event=event, ticket_type_id=data["ticket_type_id"])

        hold = hold_general_admission(
            event=event,
            ticket_type=ticket_type,
            user=user,
            quantity=data["quantity"],
            access_code=data["access_code"],
        )
        return Response(GeneralAdmissionHoldSerializer(hold).data, status=status.HTTP_201_CREATED)


class GeneralAdmissionHoldDetailView(APIView):
    @extend_schema(
        operation_id="events_ga_holds_retrieve", responses={200: GeneralAdmissionHoldSerializer}
    )
    def get(self, request: Request, event_id: uuid.UUID, hold_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        event = get_public_event(event_id=event_id)
        hold = get_general_admission_hold_for_user(event=event, hold_id=hold_id, user=user)
        return Response(GeneralAdmissionHoldSerializer(hold).data)

    @extend_schema(
        operation_id="events_ga_holds_extend",
        request=None,
        responses={200: GeneralAdmissionHoldSerializer},
    )
    def patch(self, request: Request, event_id: uuid.UUID, hold_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        event = get_public_event(event_id=event_id)
        hold = get_general_admission_hold_for_user(event=event, hold_id=hold_id, user=user)
        hold = extend_general_admission_hold(hold=hold, user=user)
        return Response(GeneralAdmissionHoldSerializer(hold).data)

    @extend_schema(operation_id="events_ga_holds_release", responses={204: None})
    def delete(self, request: Request, event_id: uuid.UUID, hold_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        event = get_public_event(event_id=event_id)
        hold = get_general_admission_hold_for_user(event=event, hold_id=hold_id, user=user)
        release_general_admission_hold(hold=hold, user=user)
        return Response(status=status.HTTP_204_NO_CONTENT)
