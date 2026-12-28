import uuid
from typing import cast

from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.checkin.api.serializers import (
    CheckInSyncRequestSerializer,
    ManifestSerializer,
    ScanOutcomeSerializer,
)
from apps.checkin.selectors import list_manifest_tickets_for_event
from apps.checkin.services import ScanInput, sync_scan_batch
from apps.events.selectors import get_event_for_organization
from apps.organizations.selectors import get_organization_for_user
from apps.tickets.signing import public_key_base64


class CheckInManifestView(APIView):
    @extend_schema(responses={200: ManifestSerializer})
    def get(self, request: Request, organization_id: uuid.UUID, event_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        event = get_event_for_organization(organization=organization, event_id=event_id)

        tickets = list_manifest_tickets_for_event(event=event)
        data = {
            "public_key": public_key_base64(),
            "tickets": [
                {"id": ticket.id, "version": ticket.version, "status": ticket.status}
                for ticket in tickets
            ],
        }
        return Response(ManifestSerializer(data).data)


class CheckInSyncView(APIView):
    @extend_schema(
        request=CheckInSyncRequestSerializer, responses={200: ScanOutcomeSerializer(many=True)}
    )
    def post(self, request: Request, organization_id: uuid.UUID, event_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        organization = get_organization_for_user(organization_id=organization_id, user=user)
        event = get_event_for_organization(organization=organization, event_id=event_id)

        serializer = CheckInSyncRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        device_id = serializer.validated_data["device_id"]
        scans = [
            ScanInput(
                client_scan_id=item["client_scan_id"],
                qr_payload=item["qr_payload"],
                device_id=device_id,
                scanned_at=item["scanned_at"],
            )
            for item in serializer.validated_data["scans"]
        ]

        outcomes = sync_scan_batch(event=event, scanner=user, scans=scans)
        return Response(ScanOutcomeSerializer(outcomes, many=True).data)
