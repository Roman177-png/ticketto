from rest_framework import serializers

from apps.tickets.models import Ticket
from apps.tickets.services import qr_payload_for


class TicketTransferSerializer(serializers.Serializer):
    to_email = serializers.EmailField()


class TicketTransferredSerializer(serializers.Serializer):
    """Deliberately excludes qr_payload: the old owner must not be handed a
    still-valid scan code for a ticket they no longer hold."""

    id = serializers.UUIDField(read_only=True)
    status = serializers.CharField(read_only=True)
    transferred_to = serializers.EmailField(source="owner.email", read_only=True)


class TicketSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    event_id = serializers.UUIDField(read_only=True)
    event_name = serializers.CharField(source="event.name", read_only=True)
    venue_name = serializers.CharField(source="event.venue.name", read_only=True)
    starts_at = serializers.DateTimeField(source="event.starts_at", read_only=True)
    row_name = serializers.CharField(source="seat.row.name", read_only=True)
    seat_label = serializers.CharField(source="seat.label", read_only=True)
    price_tier_name = serializers.CharField(source="order_item.price_tier.name", read_only=True)
    status = serializers.CharField(read_only=True)
    qr_payload = serializers.SerializerMethodField()
    pdf_ready = serializers.SerializerMethodField()

    def get_qr_payload(self, ticket: Ticket) -> str:
        return qr_payload_for(ticket=ticket)

    def get_pdf_ready(self, ticket: Ticket) -> bool:
        return bool(ticket.pdf_path)
