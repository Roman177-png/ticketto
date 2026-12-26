from rest_framework import serializers


class CheckoutSessionSerializer(serializers.Serializer):
    checkout_url = serializers.CharField(read_only=True)


class PaymentSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    order_id = serializers.UUIDField(read_only=True)
    status = serializers.CharField(read_only=True)
    provider = serializers.CharField(read_only=True)
    amount_total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    currency = serializers.CharField(read_only=True)
