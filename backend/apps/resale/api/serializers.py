from decimal import Decimal

from rest_framework import serializers


class ListingSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    ticket_id = serializers.UUIDField(read_only=True)
    status = serializers.CharField(read_only=True)
    price_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    price_currency = serializers.CharField(read_only=True)
    row_name = serializers.CharField(source="ticket.seat.row.name", read_only=True)
    seat_label = serializers.CharField(source="ticket.seat.label", read_only=True)
    created_at = serializers.DateTimeField(read_only=True)


class ListingCreateSerializer(serializers.Serializer):
    ticket_id = serializers.UUIDField()
    price_amount = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0.01")
    )
