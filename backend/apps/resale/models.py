from django.db import models
from django.db.models import Q

from apps.accounts.models import User
from apps.common.models import BaseModel
from apps.orders.models import Order
from apps.tickets.models import Ticket


class Listing(BaseModel):
    class Status(models.TextChoices):
        LISTED = "listed", "Listed"
        SOLD = "sold", "Sold"
        CANCELLED = "cancelled", "Cancelled"

    ticket = models.ForeignKey(Ticket, on_delete=models.PROTECT, related_name="resale_listings")
    seller = models.ForeignKey(User, on_delete=models.PROTECT, related_name="resale_listings")
    order = models.OneToOneField(
        Order, on_delete=models.PROTECT, null=True, blank=True, related_name="resale_listing"
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.LISTED)
    price_amount = models.DecimalField(max_digits=10, decimal_places=2)
    price_currency = models.CharField(max_length=3)
    seller_payout_amount = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    payout_settled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["ticket"],
                condition=Q(status="listed"),
                name="unique_active_listing_per_ticket",
            ),
            models.CheckConstraint(
                condition=Q(price_amount__gt=0), name="resale_listing_price_positive"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.ticket_id} / {self.status}"
