"""
Low-level Binance Futures (USDT-M) REST API client.

Handles:
  - HMAC-SHA256 request signing
  - Timestamp injection
  - HTTP retries with back-off
  - Uniform error extraction and logging
"""

from __future__ import annotations

import hashlib
import hmac
import time
from decimal import Decimal
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .logging_config import get_logger

logger = get_logger(__name__)

BASE_URL = "https://testnet.binancefuture.com"
RECV_WINDOW = 5000          # milliseconds; max clock skew tolerated


def _build_session() -> requests.Session:
    """Session with automatic retries on transient network errors."""
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "POST", "DELETE"],
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


class BinanceFuturesClient:
    """Thin wrapper around the Binance USDT-M Futures REST API."""

    def __init__(self, api_key: str, api_secret: str, base_url: str = BASE_URL) -> None:
        if not api_key or not api_secret:
            raise ValueError("API key and secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret
        self._base_url = base_url.rstrip("/")
        self._session = _build_session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.info("BinanceFuturesClient initialised (base_url=%s)", self._base_url)

    # ──────────────────────────────────────────────────────────────
    # Internal helpers
    # ──────────────────────────────────────────────────────────────

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Append timestamp + HMAC-SHA256 signature to a params dict."""
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = RECV_WINDOW
        query_string = urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Dict[str, Any]:
        """
        Execute an HTTP request and return the parsed JSON body.
        Raises RuntimeError on API-level errors.
        """
        params = params or {}
        if signed:
            params = self._sign(params)

        url = f"{self._base_url}{path}"
        logger.debug("→ %s %s  params=%s", method.upper(), url, {k: v for k, v in params.items() if k != "signature"})

        try:
            if method.upper() in ("GET", "DELETE"):
                resp = self._session.request(method, url, params=params, timeout=10)
            else:
                resp = self._session.request(method, url, data=params, timeout=10)
        except requests.exceptions.Timeout:
            logger.error("Request timed out: %s %s", method, url)
            raise RuntimeError("Network timeout — please check your connection and try again.")
        except requests.exceptions.ConnectionError as exc:
            logger.error("Connection error: %s", exc)
            raise RuntimeError(f"Could not reach Binance Futures Testnet ({exc}).")

        logger.debug("← HTTP %s  body=%s", resp.status_code, resp.text[:500])

        try:
            body = resp.json()
        except ValueError:
            logger.error("Non-JSON response (status=%s): %s", resp.status_code, resp.text[:200])
            raise RuntimeError(f"Unexpected response (HTTP {resp.status_code}).")

        if not resp.ok or (isinstance(body, dict) and "code" in body and body["code"] != 200):
            code = body.get("code", resp.status_code)
            msg = body.get("msg", resp.reason)
            logger.error("API error  code=%s  msg=%s", code, msg)
            raise RuntimeError(f"Binance API error [{code}]: {msg}")

        return body

    # ──────────────────────────────────────────────────────────────
    # Public API methods
    # ──────────────────────────────────────────────────────────────

    def ping(self) -> bool:
        """Returns True if the API is reachable."""
        try:
            self._request("GET", "/fapi/v1/ping")
            logger.info("Ping OK")
            return True
        except RuntimeError:
            return False

    def get_exchange_info(self) -> Dict[str, Any]:
        """Fetch exchange metadata (symbol filters, precision, etc.)."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def get_account(self) -> Dict[str, Any]:
        """Fetch account information including balances."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Decimal,
        price: Optional[Decimal] = None,
        stop_price: Optional[Decimal] = None,
        time_in_force: str = "GTC",
    ) -> Dict[str, Any]:
        """
        Place a new order on Binance Futures Testnet.

        Args:
            symbol:        Trading pair, e.g. 'BTCUSDT'.
            side:          'BUY' or 'SELL'.
            order_type:    'MARKET', 'LIMIT', 'STOP_MARKET', or 'STOP'.
            quantity:      Order size (positive Decimal).
            price:         Limit price (required for LIMIT / STOP orders).
            stop_price:    Trigger price (required for STOP_MARKET / STOP orders).
            time_in_force: GTC | IOC | FOK (ignored for MARKET orders).

        Returns:
            Parsed JSON response from Binance.
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": str(quantity),
        }

        if order_type == "LIMIT":
            params["price"] = str(price)
            params["timeInForce"] = time_in_force

        elif order_type == "STOP":                # stop-limit
            params["price"] = str(price)          # limit price
            params["stopPrice"] = str(stop_price) # trigger price
            params["timeInForce"] = time_in_force

        elif order_type == "STOP_MARKET":
            params["stopPrice"] = str(stop_price)

        logger.info(
            "Placing order  symbol=%s  side=%s  type=%s  qty=%s  price=%s  stopPrice=%s",
            symbol, side, order_type, quantity, price, stop_price,
        )
        return self._request("POST", "/fapi/v1/order", params=params, signed=True)

    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Query a single order by ID."""
        return self._request(
            "GET",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an open order."""
        logger.info("Cancelling order  symbol=%s  orderId=%s", symbol, order_id)
        return self._request(
            "DELETE",
            "/fapi/v1/order",
            params={"symbol": symbol, "orderId": order_id},
            signed=True,
        )
