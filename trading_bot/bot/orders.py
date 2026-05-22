"""
Order orchestration layer.

Bridges the validated CLI inputs → BinanceFuturesClient → formatted output.
Keeps the CLI layer free of business logic and the client layer free of UX concerns.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Optional

from .client import BinanceFuturesClient
from .logging_config import get_logger
from .validators import validate_all

logger = get_logger(__name__)


# ────────────────────────────────────────────────────────────────
# Formatting helpers
# ────────────────────────────────────────────────────────────────

_SEP = "─" * 56


def _fmt_summary(params: dict) -> str:
    lines = [
        "",
        _SEP,
        "  ORDER REQUEST SUMMARY",
        _SEP,
        f"  Symbol     : {params['symbol']}",
        f"  Side       : {params['side']}",
        f"  Type       : {params['order_type']}",
        f"  Quantity   : {params['quantity']}",
    ]
    if params.get("price"):
        lines.append(f"  Limit Price: {params['price']}")
    if params.get("stop_price"):
        lines.append(f"  Stop Price : {params['stop_price']}")
    lines.append(_SEP)
    return "\n".join(lines)


def _fmt_response(resp: dict) -> str:
    lines = [
        "",
        _SEP,
        "  ORDER RESPONSE",
        _SEP,
        f"  Order ID   : {resp.get('orderId', 'N/A')}",
        f"  Client OID : {resp.get('clientOrderId', 'N/A')}",
        f"  Status     : {resp.get('status', 'N/A')}",
        f"  Exec Qty   : {resp.get('executedQty', '0')}",
        f"  Orig Qty   : {resp.get('origQty', 'N/A')}",
        f"  Avg Price  : {resp.get('avgPrice', 'N/A')}",
        f"  Type       : {resp.get('type', 'N/A')}",
        f"  Side       : {resp.get('side', 'N/A')}",
        f"  Time-in-Frc: {resp.get('timeInForce', 'N/A')}",
        _SEP,
    ]
    return "\n".join(lines)


# ────────────────────────────────────────────────────────────────
# Core order function
# ────────────────────────────────────────────────────────────────

def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: Optional[str | float] = None,
    stop_price: Optional[str | float] = None,
    time_in_force: str = "GTC",
) -> dict:
    """
    Validate inputs, place the order, print a human-readable summary, and
    return the raw API response dict.

    Raises:
        ValueError   – on invalid input (caught before hitting the API).
        RuntimeError – on API / network errors.
    """
    # 1. Validate ────────────────────────────────────────────────
    try:
        params = validate_all(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
    except ValueError as exc:
        logger.error("Validation failed: %s", exc)
        raise

    # 2. Print request summary ───────────────────────────────────
    print(_fmt_summary(params))

    # 3. Call API ────────────────────────────────────────────────
    try:
        response = client.place_order(
            symbol=params["symbol"],
            side=params["side"],
            order_type=params["order_type"],
            quantity=params["quantity"],
            price=params["price"],
            stop_price=params["stop_price"],
            time_in_force=time_in_force,
        )
    except RuntimeError as exc:
        logger.error("Order placement failed: %s", exc)
        print(f"\n  ✗  ORDER FAILED: {exc}\n")
        raise

    # 4. Print response ──────────────────────────────────────────
    print(_fmt_response(response))
    logger.info(
        "Order placed successfully  orderId=%s  status=%s  executedQty=%s",
        response.get("orderId"),
        response.get("status"),
        response.get("executedQty"),
    )
    print(f"  ✓  Order placed successfully!\n")
    return response
