from rest_framework import serializers

from apps.events.models import Event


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


class PriceTierSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    name = serializers.CharField(read_only=True)
    price_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    price_currency = serializers.CharField(read_only=True)
    color = serializers.CharField(read_only=True)


class PriceTierCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    price_amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0)
    price_currency = serializers.CharField(max_length=3, min_length=3)
    color = serializers.RegexField(r"^#[0-9a-fA-F]{6}$", max_length=7)


class SeatAssignmentSerializer(serializers.Serializer):
    seat_ids = serializers.ListField(child=serializers.UUIDField(), allow_empty=False)


class ZoneAssignmentSerializer(serializers.Serializer):
    zone_ids = serializers.ListField(child=serializers.UUIDField(), allow_empty=False)


class PriceAssignmentSerializer(serializers.Serializer):
    price_tier_id = serializers.UUIDField(read_only=True)
    seat_id = serializers.UUIDField(read_only=True, allow_null=True)
    zone_id = serializers.UUIDField(read_only=True, allow_null=True)


class InventorySummarySerializer(serializers.Serializer):
    seats_total = serializers.IntegerField(read_only=True)
    seats_available = serializers.IntegerField(read_only=True)
    zones_total = serializers.IntegerField(read_only=True)
    zone_capacity_total = serializers.IntegerField(read_only=True)
    zone_sold_total = serializers.IntegerField(read_only=True)
