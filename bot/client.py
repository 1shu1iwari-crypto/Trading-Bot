\
from __future__ import annotations

import hashlib
import hmac
import logging
import time
from dataclasses import dataclass
from decimal import Decimal
from typing import Any
from urllib.parse import urlencode

import requests


class BinanceAPIError(RuntimeError):
    """Raised when Binance returns an API-level error."""


class BinanceNetworkError(RuntimeError):
    """Raised when a network/transport error occurs."""


@dataclass
class OrderResult:
    raw: dict[str, Any]

    @property
    def order_id(self) -> Any:
        return self.raw.get("orderId")

    @property
    def status(self) -> Any:
        return self.raw.get("status")

    @property
    def executed_qty(self) -> Any:
        return self.raw.get("executedQty")

    @property
    def avg_price(self) -> Any:
        return self.raw.get("avgPrice") or self.raw.get("avgFillPrice")

    @property
    def symbol(self) -> Any:
        return self.raw.get("symbol")


class BinanceFuturesClient:
    """
    Small REST client for Binance USDⓈ-M Futures.

    Base URL is configurable because Binance documentation and testnet hostnames
    have changed over time. The project defaults to the user-provided testnet URL.
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = "https://testnet.binancefuture.com",
        recv_window: int = 5000,
        timeout: float = 10.0,
        logger: logging.Logger | None = None,
    ) -> None:
        self.api_key = api_key.strip()
        self.api_secret = api_secret.strip()
        self.base_url = base_url.rstrip("/")
        self.recv_window = int(recv_window)
        self.timeout = timeout
        self.logger = logger or logging.getLogger("trading_bot")
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    @staticmethod
    def _decimal_to_str(value: Decimal | str | int | float) -> str:
        return str(value)

    def _sign(self, params: dict[str, Any]) -> dict[str, Any]:
        params = dict(params)
        query = urlencode(params, doseq=True)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        signed: bool = False,
    ) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        params = params or {}

        if signed:
            params = dict(params)
            params.setdefault("timestamp", int(time.time() * 1000))
            params.setdefault("recvWindow", self.recv_window)
            params = self._sign(params)

        self.logger.info("Request %s %s params=%s", method, url, {k: v for k, v in params.items() if k != "signature"})

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=params if method.upper() in {"GET", "DELETE"} else None,
                data=params if method.upper() in {"POST", "PUT"} else None,
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            self.logger.exception("Network error calling Binance: %s", exc)
            raise BinanceNetworkError(str(exc)) from exc

        self.logger.info(
            "Response status=%s headers=%s body=%s",
            response.status_code,
            {
                k: v
                for k, v in response.headers.items()
                if k.lower().startswith("x-mbx") or k.lower() == "content-type"
            },
            response.text,
        )

        try:
            payload = response.json()
        except ValueError as exc:
            raise BinanceAPIError(f"Non-JSON response from Binance: {response.text}") from exc

        if response.status_code >= 400:
            msg = payload.get("msg") if isinstance(payload, dict) else str(payload)
            code = payload.get("code") if isinstance(payload, dict) else response.status_code
            raise BinanceAPIError(f"Binance error {code}: {msg}")

        if not isinstance(payload, dict):
            raise BinanceAPIError(f"Unexpected response payload: {payload!r}")

        return payload

    def get_server_time(self) -> dict[str, Any]:
        return self._request("GET", "/fapi/v1/time", signed=False)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Decimal,
        price: Decimal | None = None,
        stop_price: Decimal | None = None,
    ) -> OrderResult:
        params: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": self._decimal_to_str(quantity),
            "newOrderRespType": "RESULT",
        }

        if order_type == "LIMIT":
            if price is None:
                raise ValueError("price is required for LIMIT orders")
            params["timeInForce"] = "GTC"
            params["price"] = self._decimal_to_str(price)
            
        if order_type == "STOP_MARKET":
            if stop_price is None:
                raise ValueError("stop_price is required for STOP_MARKET orders")
            params["stopPrice"] = self._decimal_to_str(stop_price)

        payload = self._request("POST", "/fapi/v1/order", params=params, signed=True)
        return OrderResult(raw=payload)
