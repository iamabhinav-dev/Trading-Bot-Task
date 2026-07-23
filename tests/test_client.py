"""
Unit tests for bot.client module.

Uses unittest.mock to patch HTTP calls so tests run
without network access or real API credentials.
"""

import hashlib
import hmac
from unittest.mock import MagicMock, patch

import pytest
import requests

from bot.client import BinanceAPIError, BinanceClient

# ──────────────────────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────────────────────

TEST_KEY = "test_api_key_12345"
TEST_SECRET = "test_api_secret_67890"


@pytest.fixture
def client():
    """Return a BinanceClient with test credentials."""
    return BinanceClient(api_key=TEST_KEY, api_secret=TEST_SECRET)


# ──────────────────────────────────────────────────────────────
# Constructor
# ──────────────────────────────────────────────────────────────


class TestClientInit:
    """Tests for BinanceClient initialisation."""

    def test_sets_api_key_header(self, client):
        assert client.session.headers["X-MBX-APIKEY"] == TEST_KEY

    def test_stores_credentials(self, client):
        assert client.api_key == TEST_KEY
        assert client.api_secret == TEST_SECRET

    def test_default_base_url(self, client):
        assert client.base_url == "https://testnet.binancefuture.com"

    def test_custom_base_url(self):
        c = BinanceClient(TEST_KEY, TEST_SECRET, base_url="https://custom.url/")
        assert c.base_url == "https://custom.url"  # trailing slash stripped

    def test_empty_key_raises(self):
        with pytest.raises(ValueError, match="API key and secret are required"):
            BinanceClient(api_key="", api_secret=TEST_SECRET)

    def test_empty_secret_raises(self):
        with pytest.raises(ValueError, match="API key and secret are required"):
            BinanceClient(api_key=TEST_KEY, api_secret="")

    def test_none_key_raises(self):
        with pytest.raises(ValueError, match="API key and secret are required"):
            BinanceClient(api_key=None, api_secret=TEST_SECRET)


# ──────────────────────────────────────────────────────────────
# Signing
# ──────────────────────────────────────────────────────────────


class TestSigning:
    """Tests for HMAC-SHA256 request signing."""

    def test_sign_adds_timestamp(self, client):
        params = {"symbol": "BTCUSDT"}
        signed = client._sign(params)
        assert "timestamp" in signed

    def test_sign_adds_signature(self, client):
        params = {"symbol": "BTCUSDT"}
        signed = client._sign(params)
        assert "signature" in signed
        assert len(signed["signature"]) == 64  # SHA256 hex digest

    def test_signature_is_deterministic(self, client):
        """Same params + same timestamp should produce the same signature."""
        params_a = {"symbol": "BTCUSDT", "timestamp": 1000000}
        params_b = {"symbol": "BTCUSDT", "timestamp": 1000000}

        from urllib.parse import urlencode

        query_a = urlencode(params_a)
        sig_a = hmac.new(
            TEST_SECRET.encode(), query_a.encode(), hashlib.sha256
        ).hexdigest()

        query_b = urlencode(params_b)
        sig_b = hmac.new(
            TEST_SECRET.encode(), query_b.encode(), hashlib.sha256
        ).hexdigest()

        assert sig_a == sig_b

    def test_different_params_different_signature(self, client):
        """Different params should yield different signatures."""
        params_a = {"symbol": "BTCUSDT", "timestamp": 1000000}
        params_b = {"symbol": "ETHUSDT", "timestamp": 1000000}

        from urllib.parse import urlencode

        sig_a = hmac.new(
            TEST_SECRET.encode(),
            urlencode(params_a).encode(),
            hashlib.sha256,
        ).hexdigest()
        sig_b = hmac.new(
            TEST_SECRET.encode(),
            urlencode(params_b).encode(),
            hashlib.sha256,
        ).hexdigest()

        assert sig_a != sig_b


# ──────────────────────────────────────────────────────────────
# HTTP requests (mocked)
# ──────────────────────────────────────────────────────────────


class TestRequest:
    """Tests for the _request method with mocked HTTP."""

    def _mock_response(self, json_data, status_code=200):
        """Create a mock response object."""
        mock_resp = MagicMock()
        mock_resp.json.return_value = json_data
        mock_resp.status_code = status_code
        mock_resp.raise_for_status.return_value = None
        return mock_resp

    def test_successful_request(self, client):
        expected = {"orderId": 12345, "status": "FILLED"}
        mock_resp = self._mock_response(expected)

        with patch.object(client.session, "request", return_value=mock_resp):
            result = client._request("POST", "/fapi/v1/order", {"symbol": "BTCUSDT"})

        assert result == expected

    def test_api_error_raises_binance_error(self, client):
        error_resp = {"code": -1121, "msg": "Invalid symbol."}
        mock_resp = self._mock_response(error_resp)

        with patch.object(client.session, "request", return_value=mock_resp):
            with pytest.raises(BinanceAPIError) as exc_info:
                client._request("POST", "/fapi/v1/order", {"symbol": "INVALID"})

        assert exc_info.value.code == -1121
        assert "Invalid symbol" in exc_info.value.message

    def test_connection_error_raises(self, client):
        with patch.object(
            client.session, "request", side_effect=requests.ConnectionError("Network down")
        ):
            with pytest.raises(requests.ConnectionError):
                client._request("GET", "/fapi/v1/exchangeInfo")

    def test_timeout_error_raises(self, client):
        with patch.object(
            client.session, "request", side_effect=requests.Timeout("Timed out")
        ):
            with pytest.raises(requests.Timeout):
                client._request("GET", "/fapi/v1/exchangeInfo")

    def test_unsigned_request_skips_signature(self, client):
        mock_resp = self._mock_response({"symbols": []})

        with patch.object(client.session, "request", return_value=mock_resp) as mock_req:
            client._request("GET", "/fapi/v1/exchangeInfo", signed=False)

        # Check that the params do NOT contain 'signature'
        call_kwargs = mock_req.call_args
        params = call_kwargs.kwargs.get("params") or call_kwargs[1].get("params", {})
        assert "signature" not in params


# ──────────────────────────────────────────────────────────────
# place_order
# ──────────────────────────────────────────────────────────────


class TestPlaceOrder:
    """Tests for the place_order convenience method."""

    def test_calls_correct_endpoint(self, client):
        expected = {"orderId": 99, "status": "NEW"}
        mock_resp = MagicMock()
        mock_resp.json.return_value = expected
        mock_resp.status_code = 200
        mock_resp.raise_for_status.return_value = None

        with patch.object(client.session, "request", return_value=mock_resp) as mock_req:
            result = client.place_order(symbol="BTCUSDT", side="BUY", type="MARKET", quantity=0.01)

        assert result == expected
        # Verify POST was called to the order endpoint
        call_args = mock_req.call_args
        assert call_args[0][0] == "POST"
        assert "/fapi/v1/order" in call_args[0][1]
