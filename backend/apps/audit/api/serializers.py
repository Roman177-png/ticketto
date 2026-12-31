from rest_framework import serializers


class AuditLogEntrySerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    actor_email = serializers.CharField(read_only=True)
    action = serializers.CharField(read_only=True)
    target_type = serializers.CharField(read_only=True)
    target_id = serializers.CharField(read_only=True)
    metadata = serializers.JSONField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
