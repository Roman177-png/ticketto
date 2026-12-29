from rest_framework import serializers


class HoldCreateSerializer(serializers.Serializer):
    seat_ids = serializers.ListField(
        child=serializers.UUIDField(), allow_empty=False, min_length=1, max_length=20
    )
    access_token = serializers.CharField(required=False, allow_blank=True, default="")


class SeatHoldSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    event_id = serializers.UUIDField(read_only=True)
    status = serializers.CharField(read_only=True)
    expires_at = serializers.DateTimeField(read_only=True)
    seat_ids = serializers.ListField(child=serializers.UUIDField(), read_only=True)
