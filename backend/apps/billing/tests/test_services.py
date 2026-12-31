from decimal import Decimal

import pytest

from apps.billing.models import PlatformFeeSettings
from apps.billing.services import calculate_service_fee
from apps.common.money import Money

pytestmark = pytest.mark.django_db


def test_free_order_carries_no_fee() -> None:
    breakdown = calculate_service_fee(net_subtotal=Money(Decimal("0.00"), "PLN"), ticket_count=3)

    assert breakdown.total.amount == Decimal("0.00")
    assert breakdown.platform_commission.amount == Decimal("0.00")
    assert breakdown.payment_markup.amount == Decimal("0.00")


def test_fee_combines_flat_commission_and_percentage_markup() -> None:
    settings_row = PlatformFeeSettings(
        commission_per_ticket_amount=Decimal("1.00"), payment_cost_markup_percent=Decimal("2.00")
    )

    breakdown = calculate_service_fee(
        net_subtotal=Money(Decimal("100.00"), "PLN"), ticket_count=2, settings_row=settings_row
    )

    assert breakdown.platform_commission.amount == Decimal("2.00")  # 1 zl x 2 tickets
    assert breakdown.payment_markup.amount == Decimal("2.00")  # 2% of 100 zl
    assert breakdown.total.amount == Decimal("4.00")


def test_fee_uses_the_order_currency() -> None:
    breakdown = calculate_service_fee(net_subtotal=Money(Decimal("50.00"), "PLN"), ticket_count=1)

    assert breakdown.total.currency == "PLN"
