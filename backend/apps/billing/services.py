from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from apps.billing.models import PlatformFeeSettings
from apps.billing.selectors import get_fee_settings
from apps.common.money import Money

_CENTS = Decimal("0.01")


def _round(amount: Decimal) -> Decimal:
    return amount.quantize(_CENTS, rounding=ROUND_HALF_UP)


@dataclass(frozen=True, slots=True)
class ServiceFeeBreakdown:
    platform_commission: Money
    payment_markup: Money
    total: Money


def calculate_service_fee(
    *,
    net_subtotal: Money,
    ticket_count: int,
    settings_row: PlatformFeeSettings | None = None,
) -> ServiceFeeBreakdown:
    """The buyer-facing service fee: a flat per-ticket platform commission plus a
    markup meant to cover the processor's cut, both configurable in PlatformFeeSettings.
    A free order (net_subtotal of 0) never carries a fee, regardless of ticket_count.
    Pass settings_row when computing this for many line items at once (e.g. a whole
    seat map) to avoid re-fetching PlatformFeeSettings on every call."""
    zero = Money(Decimal("0.00"), net_subtotal.currency)
    if net_subtotal.amount == 0 or ticket_count == 0:
        return ServiceFeeBreakdown(zero, zero, zero)

    settings_row = settings_row or get_fee_settings()
    commission = Money(
        _round(settings_row.commission_per_ticket_amount * ticket_count), net_subtotal.currency
    )
    markup = Money(
        _round(net_subtotal.amount * settings_row.payment_cost_markup_percent / Decimal(100)),
        net_subtotal.currency,
    )
    return ServiceFeeBreakdown(commission, markup, commission + markup)
