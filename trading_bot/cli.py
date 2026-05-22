#!/usr/bin/env python3
"""
cli.py – Binance Futures Testnet Trading Bot
============================================

Entry point.  Reads API credentials from environment variables and delegates
all business logic to the bot package.

Environment variables (required):
    BINANCE_API_KEY    – Testnet API key
    BINANCE_API_SECRET – Testnet API secret

Usage examples
--------------
Market buy:
    python cli.py place --symbol BTCUSDT --side BUY --type MARKET --qty 0.01

Limit sell:
    python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --qty 0.01 --price 70000

Stop-limit buy:
    python cli.py place --symbol ETHUSDT --side BUY --type STOP \\
                        --qty 0.1 --price 3100 --stop-price 3050

Account info:
    python cli.py account

Ping:
    python cli.py ping
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from bot.client import BinanceFuturesClient
from bot.logging_config import get_logger, setup_logging
from bot.orders import place_order


# ────────────────────────────────────────────────────────────────
# Helpers
# ────────────────────────────────────────────────────────────────

def _load_credentials() -> tuple[str, str]:
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()
    if not api_key or not api_secret:
        print(
            "\n  ✗  Missing credentials.\n"
            "     Set BINANCE_API_KEY and BINANCE_API_SECRET as environment variables.\n"
            "     Example:\n"
            "       export BINANCE_API_KEY=your_key\n"
            "       export BINANCE_API_SECRET=your_secret\n",
            file=sys.stderr,
        )
        sys.exit(1)
    return api_key, api_secret


def _build_client() -> BinanceFuturesClient:
    api_key, api_secret = _load_credentials()
    return BinanceFuturesClient(api_key=api_key, api_secret=api_secret)


# ────────────────────────────────────────────────────────────────
# Sub-command handlers
# ────────────────────────────────────────────────────────────────

def cmd_ping(args: argparse.Namespace) -> None:
    """Check connectivity to Binance Futures Testnet."""
    client = _build_client()
    ok = client.ping()
    if ok:
        print("\n  ✓  Binance Futures Testnet is reachable.\n")
    else:
        print("\n  ✗  Could not reach Binance Futures Testnet.\n", file=sys.stderr)
        sys.exit(1)


def cmd_account(args: argparse.Namespace) -> None:
    """Print account balances."""
    logger = get_logger("cli.account")
    client = _build_client()
    try:
        info = client.get_account()
    except RuntimeError as exc:
        print(f"\n  ✗  {exc}\n", file=sys.stderr)
        sys.exit(1)

    print("\n" + "─" * 56)
    print("  ACCOUNT OVERVIEW")
    print("─" * 56)
    print(f"  Total Wallet Balance   : {info.get('totalWalletBalance', 'N/A')} USDT")
    print(f"  Unrealised PnL         : {info.get('totalUnrealizedProfit', 'N/A')} USDT")
    print(f"  Margin Balance         : {info.get('totalMarginBalance', 'N/A')} USDT")
    print(f"  Available Balance      : {info.get('availableBalance', 'N/A')} USDT")
    print("─" * 56)

    assets = [a for a in info.get("assets", []) if float(a.get("walletBalance", 0)) != 0]
    if assets:
        print(f"\n  {'Asset':<10} {'Wallet Bal':>16} {'UnPnL':>16}")
        print(f"  {'─'*10} {'─'*16} {'─'*16}")
        for a in assets:
            print(
                f"  {a['asset']:<10} {float(a['walletBalance']):>16.4f}"
                f" {float(a.get('unrealizedProfit', 0)):>16.4f}"
            )
    print()
    logger.info("Account info retrieved successfully.")


def cmd_place(args: argparse.Namespace) -> None:
    """Place a new order."""
    client = _build_client()
    try:
        place_order(
            client=client,
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.qty,
            price=args.price,
            stop_price=args.stop_price,
            time_in_force=args.tif,
        )
    except (ValueError, RuntimeError) as exc:
        print(f"\n  ✗  {exc}\n", file=sys.stderr)
        sys.exit(1)


# ────────────────────────────────────────────────────────────────
# Parser setup
# ────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet Trading Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Console log verbosity (default: INFO; file always gets DEBUG).",
    )

    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    # ── ping ────────────────────────────────────────────────────
    sub.add_parser("ping", help="Check API connectivity.")

    # ── account ─────────────────────────────────────────────────
    sub.add_parser("account", help="Show account balances.")

    # ── place ────────────────────────────────────────────────────
    place = sub.add_parser("place", help="Place a new futures order.")
    place.add_argument("--symbol",     required=True,  metavar="SYMBOL",
                       help="Trading pair, e.g. BTCUSDT.")
    place.add_argument("--side",       required=True,  choices=["BUY", "SELL"],
                       help="Order direction.")
    place.add_argument("--type",       required=True,
                       choices=["MARKET", "LIMIT", "STOP_MARKET", "STOP"],
                       metavar="TYPE",
                       help="Order type: MARKET | LIMIT | STOP_MARKET | STOP (stop-limit).")
    place.add_argument("--qty",        required=True,  type=float, metavar="QTY",
                       help="Order quantity (base asset).")
    place.add_argument("--price",      type=float, metavar="PRICE",
                       help="Limit price (required for LIMIT and STOP orders).")
    place.add_argument("--stop-price", type=float, metavar="STOP_PRICE",
                       dest="stop_price",
                       help="Trigger price (required for STOP_MARKET and STOP orders).")
    place.add_argument("--tif",        default="GTC",
                       choices=["GTC", "IOC", "FOK"],
                       help="Time-in-force for LIMIT/STOP orders (default: GTC).")

    return parser


# ────────────────────────────────────────────────────────────────
# Main
# ────────────────────────────────────────────────────────────────

COMMAND_MAP = {
    "ping":    cmd_ping,
    "account": cmd_account,
    "place":   cmd_place,
}


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    setup_logging(log_level=args.log_level)
    logger = get_logger("cli")
    logger.debug("Parsed args: %s", vars(args))

    handler = COMMAND_MAP.get(args.command)
    if handler is None:
        parser.print_help()
        sys.exit(1)

    handler(args)


if __name__ == "__main__":
    main()
