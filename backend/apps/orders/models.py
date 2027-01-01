from django.db import models

from apps.accounts.models import User
from apps.common.models import BaseModel
from apps.events.models import Event, TicketType
from apps.inventory.models import GeneralAdmissionHold, SeatHold
from apps.venues.models import Seat


class DiscountCode(BaseModel):
    class Kind(models.TextChoices):
        PERCENTAGE = "percentage", "Percentage"
        FIXED = "fixed", "Fixed amount"

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="discount_codes")
    code = models.CharField(max_length=40)
    kind = models.CharField(max_length=20, choices=Kind.choices)
    percent_off = models.PositiveSmallIntegerField(null=True, blank=True)
    amount_off = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, blank=True, default="")
    max_uses = models.PositiveIntegerField()
    used_count = models.PositiveIntegerField(default=0)
    valid_from = models.DateTimeField()
    valid_until = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["event", "code"], name="unique_discount_code_per_event"
            ),
            models.CheckConstraint(
                condition=models.Q(used_count__lte=models.F("max_uses")),
                name="discount_code_used_lte_max_uses",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(kind="percentage", percent_off__isnull=False, amount_off__isnull=True)
                    | models.Q(kind="fixed", amount_off__isnull=False, percent_off__isnull=True)
                ),
                name="discount_code_kind_matches_value",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.event_id} / {self.code}"


class Order(BaseModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        AWAITING_PAYMENT = "awaiting_payment", "Awaiting payment"
        PAID = "paid", "Paid"
        EXPIRED = "expired", "Expired"
        CANCELLED = "cancelled", "Cancelled"
        REFUNDED = "refunded", "Refunded"

    class Kind(models.TextChoices):
        PRIMARY = "primary", "Primary"
        RESALE = "resale", "Resale"

    event = models.ForeignKey(Event, on_delete=models.PROTECT, related_name="orders")
    buyer = models.ForeignKey(User, on_delete=models.PROTECT, related_name="orders")
    hold = models.OneToOneField(
        SeatHold, on_delete=models.PROTECT, null=True, blank=True, related_name="order"
    )
    ga_hold = models.OneToOneField(
        GeneralAdmissionHold, on_delete=models.PROTECT, null=True, blank=True, related_name="order"
    )
    discount_code = models.ForeignKey(
        DiscountCode, on_delete=models.PROTECT, null=True, blank=True, related_name="orders"
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.PRIMARY)
    currency = models.CharField(max_length=3)
    subtotal_amount = models.DecimalField(max_digits=10, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    platform_commission_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_markup_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    service_fee_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["buyer", "status"], name="order_buyer_status_idx"),
            models.Index(fields=["status", "expires_at"], name="order_sweep_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(total_amount__gte=0), name="order_total_gte_0"
            ),
            models.CheckConstraint(
                condition=models.Q(discount_amount__lte=models.F("subtotal_amount")),
                name="order_discount_lte_subtotal",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.id} / {self.status}"


class OrderItem(BaseModel):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    seat = models.ForeignKey(
        Seat, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    ticket_type = models.ForeignKey(
        TicketType, on_delete=models.PROTECT, related_name="order_items"
    )
    unit_price_amount = models.DecimalField(max_digits=10, decimal_places=2)
    unit_price_currency = models.CharField(max_length=3)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["order", "seat"],
                condition=models.Q(seat__isnull=False),
                name="unique_seat_per_order",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.order_id} / {self.seat_id or self.ticket_type_id}"
