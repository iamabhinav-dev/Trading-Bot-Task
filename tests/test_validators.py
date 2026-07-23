"""
Unit tests for bot.validators module.

Covers all validation functions including edge cases,
boundary values, and error messages.
"""

import pytest

from bot.validators import (
    validate_all,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_symbol,
)


# ──────────────────────────────────────────────────────────────
# validate_symbol
# ──────────────────────────────────────────────────────────────


class TestValidateSymbol:
    """Tests for symbol validation."""

    def test_valid_symbol(self):
        assert validate_symbol("BTCUSDT") == "BTCUSDT"

    def test_lowercase_normalised(self):
        assert validate_symbol("btcusdt") == "BTCUSDT"

    def test_mixed_case(self):
        assert validate_symbol("BtcUsdt") == "BTCUSDT"

    def test_whitespace_trimmed(self):
        assert validate_symbol("  ETHUSDT  ") == "ETHUSDT"

    def test_empty_string_raises(self):
        with pytest.raises(ValueError, match="must not be empty"):
            validate_symbol("")

    def test_whitespace_only_raises(self):
        with pytest.raises(ValueError, match="must not be empty"):
            validate_symbol("   ")

    def test_special_chars_raises(self):
        with pytest.raises(ValueError, match="alphanumeric"):
            validate_symbol("BTC/USDT")

    def test_hyphen_raises(self):
        with pytest.raises(ValueError, match="alphanumeric"):
            validate_symbol("BTC-USDT")


# ──────────────────────────────────────────────────────────────
# validate_side
# ──────────────────────────────────────────────────────────────


class TestValidateSide:
    """Tests for side validation."""

    def test_buy(self):
        assert validate_side("BUY") == "BUY"

    def test_sell(self):
        assert validate_side("SELL") == "SELL"

    def test_lowercase_buy(self):
        assert validate_side("buy") == "BUY"

    def test_lowercase_sell(self):
        assert validate_side("sell") == "SELL"

    def test_mixed_case(self):
        assert validate_side("Buy") == "BUY"

    def test_whitespace_trimmed(self):
        assert validate_side("  BUY  ") == "BUY"

    def test_invalid_side(self):
        with pytest.raises(ValueError, match="must be one of"):
            validate_side("HOLD")

    def test_empty_raises(self):
        with pytest.raises(ValueError, match="must be one of"):
            validate_side("")


# ──────────────────────────────────────────────────────────────
# validate_order_type
# ──────────────────────────────────────────────────────────────


class TestValidateOrderType:
    """Tests for order type validation."""

    def test_market(self):
        assert validate_order_type("MARKET") == "MARKET"

    def test_limit(self):
        assert validate_order_type("LIMIT") == "LIMIT"

    def test_lowercase(self):
        assert validate_order_type("market") == "MARKET"

    def test_mixed_case(self):
        assert validate_order_type("Limit") == "LIMIT"

    def test_invalid_type(self):
        with pytest.raises(ValueError, match="must be one of"):
            validate_order_type("STOP")

    def test_empty_raises(self):
        with pytest.raises(ValueError, match="must be one of"):
            validate_order_type("")


# ──────────────────────────────────────────────────────────────
# validate_quantity
# ──────────────────────────────────────────────────────────────


class TestValidateQuantity:
    """Tests for quantity validation."""

    def test_positive_float(self):
        assert validate_quantity(0.01) == 0.01

    def test_positive_int(self):
        assert validate_quantity(5) == 5.0

    def test_string_number(self):
        assert validate_quantity("1.5") == 1.5

    def test_large_quantity(self):
        assert validate_quantity(1000000) == 1000000.0

    def test_zero_raises(self):
        with pytest.raises(ValueError, match="must be positive"):
            validate_quantity(0)

    def test_negative_raises(self):
        with pytest.raises(ValueError, match="must be positive"):
            validate_quantity(-1.0)

    def test_non_numeric_raises(self):
        with pytest.raises(ValueError, match="must be a number"):
            validate_quantity("abc")

    def test_none_raises(self):
        with pytest.raises(ValueError, match="must be a number"):
            validate_quantity(None)


# ──────────────────────────────────────────────────────────────
# validate_price
# ──────────────────────────────────────────────────────────────


class TestValidatePrice:
    """Tests for price validation."""

    def test_limit_with_valid_price(self):
        assert validate_price(50000.0, "LIMIT") == 50000.0

    def test_limit_with_string_price(self):
        assert validate_price("2500.50", "LIMIT") == 2500.50

    def test_limit_without_price_raises(self):
        with pytest.raises(ValueError, match="required for LIMIT"):
            validate_price(None, "LIMIT")

    def test_limit_zero_price_raises(self):
        with pytest.raises(ValueError, match="must be positive"):
            validate_price(0, "LIMIT")

    def test_limit_negative_price_raises(self):
        with pytest.raises(ValueError, match="must be positive"):
            validate_price(-100, "LIMIT")

    def test_limit_non_numeric_raises(self):
        with pytest.raises(ValueError, match="must be a number"):
            validate_price("abc", "LIMIT")

    def test_market_ignores_price(self):
        assert validate_price(50000, "MARKET") is None

    def test_market_none_price(self):
        assert validate_price(None, "MARKET") is None


# ──────────────────────────────────────────────────────────────
# validate_all
# ──────────────────────────────────────────────────────────────


class TestValidateAll:
    """Tests for the orchestrator validate_all function."""

    def test_valid_market_order(self):
        result = validate_all(
            symbol="BTCUSDT",
            side="BUY",
            order_type="MARKET",
            quantity=0.01,
        )
        assert result == {
            "symbol": "BTCUSDT",
            "side": "BUY",
            "order_type": "MARKET",
            "quantity": 0.01,
            "price": None,
        }

    def test_valid_limit_order(self):
        result = validate_all(
            symbol="ETHUSDT",
            side="SELL",
            order_type="LIMIT",
            quantity=0.5,
            price=2500.0,
        )
        assert result == {
            "symbol": "ETHUSDT",
            "side": "SELL",
            "order_type": "LIMIT",
            "quantity": 0.5,
            "price": 2500.0,
        }

    def test_normalises_inputs(self):
        result = validate_all(
            symbol="btcusdt",
            side="buy",
            order_type="market",
            quantity="0.01",
        )
        assert result["symbol"] == "BTCUSDT"
        assert result["side"] == "BUY"
        assert result["order_type"] == "MARKET"
        assert result["quantity"] == 0.01

    def test_limit_missing_price_raises(self):
        with pytest.raises(ValueError, match="required for LIMIT"):
            validate_all(
                symbol="BTCUSDT",
                side="BUY",
                order_type="LIMIT",
                quantity=0.01,
            )

    def test_invalid_symbol_raises(self):
        with pytest.raises(ValueError):
            validate_all(
                symbol="",
                side="BUY",
                order_type="MARKET",
                quantity=0.01,
            )

    def test_invalid_quantity_raises(self):
        with pytest.raises(ValueError):
            validate_all(
                symbol="BTCUSDT",
                side="BUY",
                order_type="MARKET",
                quantity=-1,
            )
