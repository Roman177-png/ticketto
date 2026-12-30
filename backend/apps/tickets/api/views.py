import uuid
from typing import cast

from django.http import HttpResponse
from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.common.exceptions import NotFoundError
from apps.common.storage import FileNotStoredError, get_file_storage
from apps.tickets.api.serializers import (
    TicketSerializer,
    TicketTransferredSerializer,
    TicketTransferSerializer,
)
from apps.tickets.selectors import get_ticket_for_owner, list_tickets_for_owner
from apps.tickets.services import transfer_ticket


class TicketListView(APIView):
    @extend_schema(operation_id="tickets_list", responses={200: TicketSerializer(many=True)})
    def get(self, request: Request) -> Response:
        user = cast(User, request.user)
        tickets = list_tickets_for_owner(owner=user)
        return Response(TicketSerializer(tickets, many=True).data)


class TicketDetailView(APIView):
    @extend_schema(operation_id="tickets_retrieve", responses={200: TicketSerializer})
    def get(self, request: Request, ticket_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        ticket = get_ticket_for_owner(ticket_id=ticket_id, owner=user)
        return Response(TicketSerializer(ticket).data)


class TicketTransferView(APIView):
    @extend_schema(
        operation_id="tickets_transfer",
        request=TicketTransferSerializer,
        responses={200: TicketTransferredSerializer},
    )
    def post(self, request: Request, ticket_id: uuid.UUID) -> Response:
        user = cast(User, request.user)
        ticket = get_ticket_for_owner(ticket_id=ticket_id, owner=user)

        serializer = TicketTransferSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        ticket = transfer_ticket(
            ticket=ticket, from_user=user, to_email=serializer.validated_data["to_email"]
        )
        return Response(TicketTransferredSerializer(ticket).data)


class TicketPdfDownloadView(APIView):
    @extend_schema(operation_id="tickets_download_pdf", responses={200: None})
    def get(self, request: Request, ticket_id: uuid.UUID) -> HttpResponse:
        user = cast(User, request.user)
        ticket = get_ticket_for_owner(ticket_id=ticket_id, owner=user)
        if not ticket.pdf_path:
            raise NotFoundError("The PDF for this ticket has not been generated yet.")

        try:
            pdf_bytes = get_file_storage().read(path=ticket.pdf_path)
        except FileNotStoredError as exc:
            raise NotFoundError("The PDF for this ticket is not available.") from exc

        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="ticket-{ticket.id}.pdf"'
        return response
