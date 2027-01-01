from rest_framework import serializers


class DailySalesPointSerializer(serializers.Serializer):
    date = serializers.CharField(read_only=True)
    tickets_sold = serializers.IntegerField(read_only=True)
    revenue_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)


class TierRevenueSerializer(serializers.Serializer):
    ticket_type_id = serializers.UUIDField(read_only=True)
    ticket_type_name = serializers.CharField(read_only=True)
    tickets_sold = serializers.IntegerField(read_only=True)
    revenue_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    revenue_currency = serializers.CharField(read_only=True)


class SeatOccupancyPointSerializer(serializers.Serializer):
    seat_id = serializers.UUIDField(read_only=True)
    row_name = serializers.CharField(read_only=True)
    seat_label = serializers.CharField(read_only=True)
    x = serializers.FloatField(read_only=True)
    y = serializers.FloatField(read_only=True)
    status = serializers.CharField(read_only=True)


class CheckInRateSerializer(serializers.Serializer):
    tickets_valid = serializers.IntegerField(read_only=True)
    checked_in = serializers.IntegerField(read_only=True)
    percentage = serializers.FloatField(read_only=True)


class EventAnalyticsOverviewSerializer(serializers.Serializer):
    sales_over_time = DailySalesPointSerializer(many=True, read_only=True)
    revenue_per_tier = TierRevenueSerializer(many=True, read_only=True)
    checkin_rate = CheckInRateSerializer(read_only=True)
