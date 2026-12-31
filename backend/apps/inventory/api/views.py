import uuid
from typing import cast

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.events.selectors import get_public_event
from apps.inventory.api.serializers import HoldCreateSerializer, SeatHoldSerializer
from apps.inventory.models import SeatHold
from apps.inventory.selectors import get_seat_hold_for_user, list_seat_ids_for_hold
from apps.inventory.services import extend_hold, hold_seats, release_hold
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
