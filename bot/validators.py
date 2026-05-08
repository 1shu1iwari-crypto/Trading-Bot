\
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import re


class ValidationError(ValueError):
    """Raised when CLI or order input fails validation."""


SYMBOL_RE = re.compile(r"^[A-Z0-9]{3,20}USDT$")


def validate_symbol(symbol: str) -> str:
    symbol = symbol.strip().upper()
    if not SYMBOL_RE.fullmatch(symbol):
        raise ValidationError(
            "Symbol must be an uppercase USDT pair like BTCUSDT, ETHUSDT, or SOLUSDT."
        )
    return symbol


def validate_side(side: str) -> str:
    side = side.strip().upper()
    if side not in {"BUY", "SELL"}:
        raise ValidationError("Side must be BUY or SELL.")
    return side


def validate_order_type(order_type: str) -> str:
    order_type = order_type.strip().upper()
    if order_type not in {"MARKET", "LIMIT", "STOP_MARKET"}:
        raise ValidationError("Order type must be MARKET, LIMIT, or STOP_MARKET.")
    return order_type


def parse_positive_decimal(value: str, field_name: str) -> Decimal:
    try:
        dec = Decimal(value)
    except (InvalidOperation, TypeError) as exc:
        raise ValidationError(f"{field_name} must be a valid number.") from exc

    if dec <= 0:
        raise ValidationError(f"{field_name} must be greater than 0.")
    return dec


def validate_quantity(quantity: str) -> Decimal:
    return parse_positive_decimal(quantity, "Quantity")


def validate_price(price: str | None) -> Decimal | None:
    if price is None or str(price).strip() == "":
        return None
    return parse_positive_decimal(str(price), "Price")


@dataclass(frozen=True)
class OrderInput:
    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Decimal | None = None
    stop_price: Decimal | None = None
