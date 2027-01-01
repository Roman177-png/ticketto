from rest_framework import serializers

from apps.events.models import Event, TicketType


class EventSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    venue_id = serializers.UUIDField(read_only=True)
    venue_name = serializers.CharField(source="venue.name", read_only=True)
    name = serializers.CharField(read_only=True)
    description = serializers.CharField(read_only=True)
    category = serializers.CharField(read_only=True)
    starts_at = serializers.DateTimeField(read_only=True)
    ends_at = serializers.DateTimeField(read_only=True)
    status = serializers.CharField(read_only=True)
    max_tickets_per_person = serializers.IntegerField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)


class EventCreateSerializer(serializers.Serializer):
    venue_id = serializers.UUIDField()
    name = serializers.CharField(max_length=200)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    category = serializers.ChoiceField(choices=Event.Category.choices, default=Event.Category.OTHER)
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    max_tickets_per_person = serializers.IntegerField(
        min_value=1, required=False, allow_null=True, default=None
    )


class EventTransitionSerializer(serializers.Serializer):
    to_status = serializers.ChoiceField(choices=Event.Status.choices)


class TicketTypeSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    name = serializers.CharField(read_only=True)
    price_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    price_currency = serializers.CharField(read_only=True)
    color = serializers.CharField(read_only=True)
    capacity = serializers.IntegerField(read_only=True, allow_null=True)
    held = serializers.IntegerField(read_only=True)
    sold = serializers.IntegerField(read_only=True)
    sales_start_at = serializers.DateTimeField(read_only=True, allow_null=True)
    sales_end_at = serializers.DateTimeField(read_only=True, allow_null=True)
    per_order_limit = serializers.IntegerField(read_only=True, allow_null=True)
    per_buyer_limit = serializers.IntegerField(read_only=True, allow_null=True)
    visibility = serializers.CharField(read_only=True)
    access_code = serializers.CharField(read_only=True)


class TicketTypeCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    price_amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0)
    price_currency = serializers.CharField(max_length=3, min_length=3)
    color = serializers.RegexField(r"^#[0-9a-fA-F]{6}$", max_length=7)
    capacity = serializers.IntegerField(min_value=1, required=False, allow_null=True, default=None)
    sales_start_at = serializers.DateTimeField(required=False, allow_null=True, default=None)
    sales_end_at = serializers.DateTimeField(required=False, allow_null=True, default=None)
    per_order_limit = serializers.IntegerField(
        min_value=1, required=False, allow_null=True, default=None
    )
    per_buyer_limit = serializers.IntegerField(
        min_value=1, required=False, allow_null=True, default=None
    )
    visibility = serializers.ChoiceField(
        choices=TicketType.Visibility.choices, default=TicketType.Visibility.PUBLIC
    )
    access_code = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    access_code_max_uses = serializers.IntegerField(
        min_value=1, required=False, allow_null=True, default=None
    )


class SeatAssignmentSerializer(serializers.Serializer):
    seat_ids = serializers.ListField(child=serializers.UUIDField(), allow_empty=False)


class PriceAssignmentSerializer(serializers.Serializer):
    ticket_type_id = serializers.UUIDField(read_only=True)
    seat_id = serializers.UUIDField(read_only=True)


class InventorySummarySerializer(serializers.Serializer):
    seats_total = serializers.IntegerField(read_only=True)
    seats_available = serializers.IntegerField(read_only=True)
    ga_types_total = serializers.IntegerField(read_only=True)
    ga_capacity_total = serializers.IntegerField(read_only=True)
    ga_sold_total = serializers.IntegerField(read_only=True)
    ga_held_total = serializers.IntegerField(read_only=True)
