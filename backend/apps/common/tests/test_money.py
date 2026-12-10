from decimal import Decimal

import pytest

from apps.common.money import CurrencyMismatchError, Money


def test_money_rejects_float_amount() -> None:
    with pytest.raises(TypeError):
        Money(1.5, "PLN")  # type: ignore[arg-type]


def test_money_normalizes_currency_case() -> None:
    money = Money(Decimal("10.00"), "pln")

    assert money.currency == "PLN"


def test_money_addition_same_currency() -> None:
    total = Money(Decimal("10.00"), "PLN") + Money(Decimal("5.50"), "PLN")

    assert total == Money(Decimal("15.50"), "PLN")


def test_money_addition_rejects_currency_mismatch() -> None:
    with pytest.raises(CurrencyMismatchError):
        Money(Decimal("10.00"), "PLN") + Money(Decimal("5.00"), "EUR")


def test_money_multiplication_rejects_float_factor() -> None:
    with pytest.raises(TypeError):
        Money(Decimal("10.00"), "PLN") * 1.5  # type: ignore[operator]


def test_money_is_negative() -> None:
    assert Money(Decimal("-1.00"), "PLN").is_negative() is True
    assert Money(Decimal("1.00"), "PLN").is_negative() is False
