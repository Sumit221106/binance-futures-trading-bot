"""
Input validation for order parameters.
Raises ValueError with descriptive messages on any invalid input.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET", "STOP"}   # STOP = stop-limit


def validate_symbol(symbol: str) -> str:
    """Normalise and basic-validate a trading symbol."""
    symbol = symbol.strip().upper()
    if not symbol:
        raise ValueError("Symbol must not be empty.")
    if not symbol.isalnum():
        raise ValueError(f"Symbol '{symbol}' contains invalid characters. Use alphanumerics only (e.g. BTCUSDT).")
    return symbol


def validate_side(side: str) -> str:
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(f"Side must be one of {sorted(VALID_SIDES)}, got '{side}'.")
    return side


def validate_order_type(order_type: str) -> str:
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Order type must be one of {sorted(VALID_ORDER_TYPES)}, got '{order_type}'."
        )
    return order_type


def validate_quantity(quantity: str | float) -> Decimal:
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValueError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be positive, got {qty}.")
    return qty


def validate_price(price: Optional[str | float], *, required: bool = False) -> Optional[Decimal]:
    if price is None or str(price).strip() == "":
        if required:
            raise ValueError("Price is required for LIMIT / STOP orders.")
        return None
    try:
        p = Decimal(str(price))
    except InvalidOperation:
        raise ValueError(f"Price '{price}' is not a valid number.")
    if p <= 0:
        raise ValueError(f"Price must be positive, got {p}.")
    return p


def validate_stop_price(stop_price: Optional[str | float], *, required: bool = False) -> Optional[Decimal]:
    if stop_price is None or str(stop_price).strip() == "":
        if required:
            raise ValueError("Stop price is required for STOP orders.")
        return None
    try:
        sp = Decimal(str(stop_price))
    except InvalidOperation:
        raise ValueError(f"Stop price '{stop_price}' is not a valid number.")
    if sp <= 0:
        raise ValueError(f"Stop price must be positive, got {sp}.")
    return sp


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: Optional[str | float] = None,
    stop_price: Optional[str | float] = None,
) -> dict:
    """
    Run all validations and return a clean, typed dict ready for the API layer.
    """
    ot = validate_order_type(order_type)
    price_required = ot in {"LIMIT", "STOP"}
    stop_required = ot in {"STOP", "STOP_MARKET"}

    result = {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": ot,
        "quantity": validate_quantity(quantity),
        "price": validate_price(price, required=price_required),
        "stop_price": validate_stop_price(stop_price, required=stop_required),
    }
    return result
