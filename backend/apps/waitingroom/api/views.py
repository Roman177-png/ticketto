import uuid
from typing import cast

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.events.selectors import get_event_for_organization, get_public_event
from apps.organizations.selectors import get_organization_for_user
from apps.organizations.services import require_managing_role
from apps.waitingroom.api.serializers import (
    QueueStatusSerializer,
    WaitingRoomConfigSerializer,
    WaitingRoomConfigUpdateSerializer,
)
from apps.waitingroom.selectors import get_config_for_event
from apps.waitingroom.services import QueueStatus, join_queue, set_waiting_room_config


def _serialize_status(result: QueueStatus) -> dict:
    return QueueStatusSerializer(result).data


class WaitingRoomConfigView(APIView):
    @extend_schema(
        operation_id="organizations_events_waiting_room_retrieve",
        responses={200: WaitingRoomConfigSerializer},
    )
    def get(self, request: Request, organization_id: uuid.UUID, event_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        event = get_event_for_organization(organization=organization, event_id=event_id)
        config = get_config_for_event(event=event)
        data = {
            "enabled": config.enabled if config else False,
            "admit_rate_per_minute": config.admit_rate_per_minute if config else 60,
        }
        return Response(WaitingRoomConfigSerializer(data).data)

    @extend_schema(
        operation_id="organizations_events_waiting_room_update",
        request=WaitingRoomConfigUpdateSerializer,
        responses={200: WaitingRoomConfigSerializer},
    )
    def put(self, request: Request, organization_id: uuid.UUID, event_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        require_managing_role(organization=organization, user=user)
        event = get_event_for_organization(organization=organization, event_id=event_id)

        serializer = WaitingRoomConfigUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        config = set_waiting_room_config(event=event, **serializer.validated_data)
        return Response(WaitingRoomConfigSerializer(config).data)


class WaitingRoomQueueView(APIView):
    @extend_schema(
        operation_id="events_waiting_room_status_retrieve", responses={200: QueueStatusSerializer}
    )
    def get(self, request: Request, event_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        event = get_public_event(event_id=event_id)
        result = join_queue(event=event, user=user)
        return Response(_serialize_status(result))

    @extend_schema(
        operation_id="events_waiting_room_join_create",
        request=None,
        responses={200: QueueStatusSerializer},
    )
    def post(self, request: Request, event_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        event = get_public_event(event_id=event_id)
        result = join_queue(event=event, user=user)
        return Response(_serialize_status(result), status=status.HTTP_200_OK)
