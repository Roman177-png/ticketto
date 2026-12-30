from rest_framework import serializers

from apps.orders.models import DiscountCode


class OrderCreateSerializer(serializers.Serializer):
    hold_id = serializers.UUIDField()


class OrderItemSerializer(serializers.Serializer):
    seat_id = serializers.UUIDField(read_only=True)
    price_tier_id = serializers.UUIDField(read_only=True)
    unit_price_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    unit_price_currency = serializers.CharField(read_only=True)


class OrderSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    event_id = serializers.UUIDField(read_only=True)
    status = serializers.CharField(read_only=True)
    currency = serializers.CharField(read_only=True)
    subtotal_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    discount_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    service_fee_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    total_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    expires_at = serializers.DateTimeField(read_only=True, allow_null=True)
    created_at = serializers.DateTimeField(read_only=True)
    items = OrderItemSerializer(many=True, read_only=True)


class CancellationRefundReportSerializer(serializers.Serializer):
    total = serializers.IntegerField(read_only=True)
    refunded = serializers.IntegerField(read_only=True)
    pending = serializers.IntegerField(read_only=True)


class DiscountApplySerializer(serializers.Serializer):
    code = serializers.CharField(max_length=40)


class DiscountCodeSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    code = serializers.CharField(read_only=True)
    kind = serializers.CharField(read_only=True)
    percent_off = serializers.IntegerField(read_only=True, allow_null=True)
    amount_off = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True, allow_null=True
    )
    currency = serializers.CharField(read_only=True)
    max_uses = serializers.IntegerField(read_only=True)
    used_count = serializers.IntegerField(read_only=True)
    valid_from = serializers.DateTimeField(read_only=True)
    valid_until = serializers.DateTimeField(read_only=True)


class DiscountCodeCreateSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=40)
    kind = serializers.ChoiceField(choices=DiscountCode.Kind.choices)
    percent_off = serializers.IntegerField(min_value=1, max_value=100, required=False, default=None)
    amount_off = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=0, required=False, default=None
    )
    currency = serializers.CharField(max_length=3, required=False, default=None, allow_null=True)
    max_uses = serializers.IntegerField(min_value=1)
    valid_from = serializers.DateTimeField()
    valid_until = serializers.DateTimeField()
