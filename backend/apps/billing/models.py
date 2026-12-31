from decimal import Decimal

from django.db import models

from apps.common.models import BaseModel


class PlatformFeeSettings(BaseModel):
    """Single-row configuration for the buyer-facing service fee. Edited through
    Django admin until Produkt 11 gives the platform its own backoffice."""

    commission_per_ticket_amount = models.DecimalField(
        max_digits=6, decimal_places=2, default=Decimal("1.00")
    )
    payment_cost_markup_percent = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("1.90")
    )

    def __str__(self) -> str:
        return "Platform fee settings"
