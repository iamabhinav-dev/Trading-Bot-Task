"""
Binance Futures Testnet API client.

Handles request signing (HMAC-SHA256), HTTP communication,
and structured error handling for the USDT-M Futures testnet.
"""

import hashlib
import hmac
import logging
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot.client")

BASE_URL = "https://testnet.binancefuture.com"


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API Error [{code}]: {message}")


class BinanceClient:
    """Lightweight wrapper around Binance Futures Testnet REST API.

    Parameters
    ----------
    api_key : str
        Testnet API key.
    api_secret : str
        Testnet API secret.
    base_url : str, optional
        Override the default testnet URL.
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = BASE_URL,
    ):
        if not api_key or not api_secret:
            raise ValueError(
                "API key and secret are required. "
                "Set them in a .env file (see .env.example)."
            )
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_server_time(self) -> int:
        """Fetch Binance server time in milliseconds.

        Falls back to local time if the request fails.
        """
        try:
            resp = self.session.get(f"{self.base_url}/fapi/v1/time", timeout=5)
            return resp.json()["serverTime"]
        except Exception:
            logger.warning("Could not fetch server time, using local time.")
            return int(time.time() * 1000)

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Add ``timestamp`` and ``signature`` to *params* (in-place)."""
        params["timestamp"] = self._get_server_time()
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = True,
    ) -> Dict[str, Any]:
        """Execute an HTTP request against the Binance API.

        Logs the full request and response at DEBUG level.
        Raises ``BinanceAPIError`` on API-level errors and
        ``requests.RequestException`` on network-level errors.
        """
        url = f"{self.base_url}{endpoint}"
        params = dict(params or {})

        if signed:
            self._sign(params)

        logger.debug(
            "API request  -> %s %s | params=%s",
            method.upper(),
            endpoint,
            {k: v for k, v in params.items() if k != "signature"},
        )

        try:
            response = self.session.request(method, url, params=params, timeout=10)
        except requests.ConnectionError:
            logger.error("Network error: unable to reach %s", url)
            raise
        except requests.Timeout:
            logger.error("Request timed out for %s", url)
            raise

        # Try to parse JSON; some errors return non-JSON bodies
        try:
            data = response.json()
        except ValueError:
            data = {"raw": response.text}

        logger.debug(
            "API response <- %s %s | status=%s body=%s",
            method.upper(),
            endpoint,
            response.status_code,
            data,
        )

        # Binance signals errors with a "code" field (negative int)
        if "code" in data and int(data["code"]) < 0:
            raise BinanceAPIError(int(data["code"]), data.get("msg", "Unknown error"))

        response.raise_for_status()
        return data

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def place_order(self, **kwargs) -> Dict[str, Any]:
        """Place a new order via ``POST /fapi/v1/order``.

        Accepted keyword arguments mirror the Binance API parameters:
        ``symbol``, ``side``, ``type``, ``quantity``, ``price``,
        ``timeInForce``, etc.
        """
        return self._request("POST", "/fapi/v1/order", params=kwargs)

    def get_exchange_info(self) -> Dict[str, Any]:
        """Retrieve exchange information (``GET /fapi/v1/exchangeInfo``)."""
        return self._request("GET", "/fapi/v1/exchangeInfo", signed=False)
