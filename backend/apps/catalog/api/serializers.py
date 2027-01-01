from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from apps.billing.models import PlatformFeeSettings
from apps.billing.selectors import get_fee_settings
from apps.billing.services import calculate_service_fee
from apps.common.money import Money
from apps.events.models import Event, TicketType


class _FeeAwareSerializer(serializers.Serializer):
    # Caches PlatformFeeSettings on the serializer instance: DRF reuses one child
    # instance across every item of a `many=True` list, so this still means a single
    # query for the whole page rather than one per event or ticket type.

    def _fee_settings(self) -> PlatformFeeSettings:
        cached: PlatformFeeSettings | None = getattr(self, "_cached_fee_settings", None)
        if cached is None:
            cached = get_fee_settings()
            self._cached_fee_settings = cached
        return cached

    def _total_price(self, *, price_amount: Decimal, price_currency: str) -> Decimal:
        fee = calculate_service_fee(
            net_subtotal=Money(price_amount, price_currency),
            ticket_count=1,
            settings_row=self._fee_settings(),
        )
        return price_amount + fee.total.amount


class PublicTicketTypeSerializer(_FeeAwareSerializer):
    id = serializers.UUIDField(read_only=True)
    name = serializers.CharField(read_only=True)
    price_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    price_currency = serializers.CharField(read_only=True)
    color = serializers.CharField(read_only=True)
    total_price_amount = serializers.SerializerMethodField()
    tickets_remaining = serializers.SerializerMethodField()

    def get_total_price_amount(self, ticket_type: TicketType) -> Decimal:
        return self._total_price(
            price_amount=ticket_type.price_amount, price_currency=ticket_type.price_currency
        )

    def get_tickets_remaining(self, ticket_type: TicketType) -> int | None:
        if ticket_type.capacity is None:
            return None
        return ticket_type.capacity - ticket_type.sold - ticket_type.held


class PublicEventListSerializer(_FeeAwareSerializer):
    id = serializers.UUIDField(read_only=True)
    name = serializers.CharField(read_only=True)
    category = serializers.CharField(read_only=True)
    status = serializers.CharField(read_only=True)
    starts_at = serializers.DateTimeField(read_only=True)
    venue_name = serializers.CharField(source="venue.name", read_only=True)
    venue_city = serializers.CharField(source="venue.city", read_only=True)
    min_price = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True, allow_null=True
    )
    max_price = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True, allow_null=True
    )
    total_min_price = serializers.SerializerMethodField()
    total_max_price = serializers.SerializerMethodField()

    def get_total_min_price(self, event: object) -> Decimal | None:
        if event.min_price is None:  # type: ignore[attr-defined]
            return None
        return self._total_price(price_amount=event.min_price, price_currency="PLN")  # type: ignore[attr-defined]

    def get_total_max_price(self, event: object) -> Decimal | None:
        if event.max_price is None:  # type: ignore[attr-defined]
            return None
        return self._total_price(price_amount=event.max_price, price_currency="PLN")  # type: ignore[attr-defined]


class PublicEventDetailSerializer(_FeeAwareSerializer):
    id = serializers.UUIDField(read_only=True)
    name = serializers.CharField(read_only=True)
    description = serializers.CharField(read_only=True)
    category = serializers.CharField(read_only=True)
    status = serializers.CharField(read_only=True)
    starts_at = serializers.DateTimeField(read_only=True)
    ends_at = serializers.DateTimeField(read_only=True)
    venue_name = serializers.CharField(source="venue.name", read_only=True)
    venue_city = serializers.CharField(source="venue.city", read_only=True)
    # Exact per-type prices below make min/max price redundant here, unlike on the list.
    ticket_types = serializers.SerializerMethodField()

    def get_ticket_types(self, event: Event) -> list[dict]:
        now = timezone.now()
        visible = [
            ticket_type
            for ticket_type in event.ticket_types.all()  # prefetched: no extra query
            if ticket_type.visibility == TicketType.Visibility.PUBLIC
            and (ticket_type.sales_start_at is None or ticket_type.sales_start_at <= now)
            and (ticket_type.sales_end_at is None or ticket_type.sales_end_at >= now)
        ]
        return list(PublicTicketTypeSerializer(visible, many=True, context=self.context).data)


class PublicEventFiltersSerializer(serializers.Serializer):
    q = serializers.CharField(required=False, allow_blank=True)
    city = serializers.CharField(required=False, allow_blank=True)
    category = serializers.ChoiceField(choices=Event.Category.choices, required=False)
    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)
    min_price = serializers.DecimalField(
        max_digits=10, decimal_places=2, required=False, min_value=0
    )
    max_price = serializers.DecimalField(
        max_digits=10, decimal_places=2, required=False, min_value=0
    )
