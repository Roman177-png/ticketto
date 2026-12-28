from rest_framework import serializers


class ManifestTicketSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    version = serializers.IntegerField(read_only=True)
    status = serializers.CharField(read_only=True)


class ManifestSerializer(serializers.Serializer):
    public_key = serializers.CharField(read_only=True)
    tickets = ManifestTicketSerializer(many=True, read_only=True)


class ScanInputSerializer(serializers.Serializer):
    client_scan_id = serializers.UUIDField()
    qr_payload = serializers.CharField()
    scanned_at = serializers.DateTimeField()


class CheckInSyncRequestSerializer(serializers.Serializer):
    device_id = serializers.CharField(max_length=64)
    scans = ScanInputSerializer(many=True)


class ScanOutcomeSerializer(serializers.Serializer):
    client_scan_id = serializers.UUIDField(read_only=True)
    result = serializers.CharField(read_only=True)
    reason = serializers.CharField(read_only=True)
    ticket_id = serializers.UUIDField(read_only=True, allow_null=True)
    row_name = serializers.CharField(read_only=True, allow_null=True)
    seat_label = serializers.CharField(read_only=True, allow_null=True)
