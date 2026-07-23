"""
Unit tests for bot.orders module.

Uses a mocked BinanceClient to verify order parameter
construction, response parsing, and logging behaviour.
"""

from unittest.mock import MagicMock, patch

import pytest

from bot.orders import format_order_response, format_order_summary, place_order


# ──────────────────────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────────────────────

SAMPLE_RESPONSE = {
    "orderId": 12345,
    "status": "FILLED",
    "side": "BUY",
    "type": "MARKET",
    "executedQty": "0.01",
    "avgPrice": "65432.10",
    "symbol": "BTCUSDT",
}


@pytest.fixture
def mock_client():
    """Return a mocked BinanceClient."""
    client = MagicMock()
    client.place_order.return_value = SAMPLE_RESPONSE
    return client


# ──────────────────────────────────────────────────────────────
# format_order_summary
# ──────────────────────────────────────────────────────────────


class TestFormatOrderSummary:
    """Tests for the order summary table builder."""

    def test_returns_table_object(self):
        table = format_order_summary("BTCUSDT", "BUY", "MARKET", 0.01, None)
        assert table is not None
        assert table.title == "Order Request"

    def test_includes_price_for_limit(self):
        table = format_order_summary("ETHUSDT", "SELL", "LIMIT", 0.5, 2500.0)
        # Verify by counting rows (5 fields including price)
        assert table.row_count == 5

    def test_excludes_price_for_market(self):
        table = format_order_summary("BTCUSDT", "BUY", "MARKET", 0.01, None)
        # Verify by counting rows (4 fields without price)
        assert table.row_count == 4


# ──────────────────────────────────────────────────────────────
# format_order_response
# ──────────────────────────────────────────────────────────────


class TestFormatOrderResponse:
    """Tests for the order response table builder."""

    def test_returns_table_object(self):
        table = format_order_response(SAMPLE_RESPONSE)
        assert table is not None
        assert table.title == "Order Response"

    def test_handles_missing_fields(self):
        """Should display N/A for missing fields."""
        table = format_order_response({"orderId": 1})
        assert table.row_count == 6  # all 6 fields still rendered

    def test_empty_response(self):
        """Should not crash on empty response."""
        table = format_order_response({})
        assert table.row_count == 6


# ──────────────────────────────────────────────────────────────
# place_order
# ──────────────────────────────────────────────────────────────


class TestPlaceOrder:
    """Tests for the place_order function."""

    def test_market_order_calls_client(self, mock_client):
        result = place_order(
            client=mock_client,
            symbol="BTCUSDT",
            side="BUY",
            order_type="MARKET",
            quantity=0.01,
        )
        mock_client.place_order.assert_called_once_with(
            symbol="BTCUSDT",
            side="BUY",
            type="MARKET",
            quantity=0.01,
        )
        assert result == SAMPLE_RESPONSE

    def test_limit_order_includes_price_and_tif(self, mock_client):
        place_order(
            client=mock_client,
            symbol="ETHUSDT",
            side="SELL",
            order_type="LIMIT",
            quantity=0.5,
            price=2500.0,
        )
        mock_client.place_order.assert_called_once_with(
            symbol="ETHUSDT",
            side="SELL",
            type="LIMIT",
            quantity=0.5,
            price=2500.0,
            timeInForce="GTC",
        )

    def test_market_order_no_price_param(self, mock_client):
        place_order(
            client=mock_client,
            symbol="BTCUSDT",
            side="BUY",
            order_type="MARKET",
            quantity=0.01,
        )
        call_kwargs = mock_client.place_order.call_args[1]
        assert "price" not in call_kwargs
        assert "timeInForce" not in call_kwargs

    def test_returns_response(self, mock_client):
        result = place_order(
            client=mock_client,
            symbol="BTCUSDT",
            side="BUY",
            order_type="MARKET",
            quantity=0.01,
        )
        assert result["orderId"] == 12345
        assert result["status"] == "FILLED"

    def test_client_error_is_reraised(self, mock_client):
        mock_client.place_order.side_effect = Exception("API down")
        with pytest.raises(Exception, match="API down"):
            place_order(
                client=mock_client,
                symbol="BTCUSDT",
                side="BUY",
                order_type="MARKET",
                quantity=0.01,
            )
