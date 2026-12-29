from rest_framework import serializers


class WaitingRoomConfigSerializer(serializers.Serializer):
    enabled = serializers.BooleanField(read_only=True)
    admit_rate_per_minute = serializers.IntegerField(read_only=True)


class WaitingRoomConfigUpdateSerializer(serializers.Serializer):
    enabled = serializers.BooleanField()
    admit_rate_per_minute = serializers.IntegerField(min_value=1)


class QueueStatusSerializer(serializers.Serializer):
    status = serializers.CharField(read_only=True)
    position = serializers.IntegerField(read_only=True, allow_null=True)
    eta_seconds = serializers.IntegerField(read_only=True, allow_null=True)
    access_token = serializers.CharField(read_only=True, allow_null=True)
