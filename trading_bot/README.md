# Binance Futures Testnet Trading Bot

A clean, production-style Python CLI for placing orders on the **Binance USDT-M Futures Testnet**.

---

## Features

| Feature | Detail |
|---|---|
| Order types | MARKET, LIMIT, STOP_MARKET, **STOP-LIMIT** (bonus) |
| Sides | BUY / SELL |
| CLI | `argparse` with clear help text and sub-commands |
| Validation | Typed, descriptive errors before any API call |
| Logging | Rotating file (`logs/trading_bot.log`) + console |
| Error handling | API errors, network timeouts, invalid inputs |
| Structure | Layered: `client` → `orders` → `cli` |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST API wrapper (signing, retries, errors)
│   ├── orders.py          # Order orchestration + formatted output
│   ├── validators.py      # Input validation (raises ValueError on bad input)
│   └── logging_config.py  # Rotating file + console logging
├── cli.py                 # CLI entry point (argparse sub-commands)
├── logs/
│   └── trading_bot.log    # Auto-created on first run
├── README.md
└── requirements.txt
```

---

## Setup

### 1. Get Testnet credentials

1. Visit [Binance Futures Testnet](https://testnet.binancefuture.com)
2. Log in (or register) with a GitHub account
3. Under **API Management**, generate a new API key + secret

### 2. Clone / unzip

```bash
unzip trading_bot.zip   # or: git clone <repo_url>
cd trading_bot
```

### 3. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Export credentials

```bash
export BINANCE_API_KEY="your_testnet_api_key"
export BINANCE_API_SECRET="your_testnet_api_secret"
```

> **Windows (PowerShell):**
> ```powershell
> $Env:BINANCE_API_KEY = "your_testnet_api_key"
> $Env:BINANCE_API_SECRET = "your_testnet_api_secret"
> ```

---

## Usage

### Check connectivity

```bash
python cli.py ping
```

### View account balances

```bash
python cli.py account
```

### Place a MARKET order

```bash
# Buy 0.01 BTC at market price
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --qty 0.01

# Sell 0.1 ETH at market price
python cli.py place --symbol ETHUSDT --side SELL --type MARKET --qty 0.1
```

### Place a LIMIT order

```bash
# Sell 0.01 BTC with a limit price of $70,000
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --qty 0.01 --price 70000

# Buy 0.5 ETH with a GTC limit at $2,800
python cli.py place --symbol ETHUSDT --side BUY --type LIMIT --qty 0.5 --price 2800 --tif GTC
```

### Place a STOP-MARKET order (bonus)

```bash
# Trigger a market sell when BTCUSDT drops to $60,000
python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --qty 0.01 --stop-price 60000
```

### Place a STOP-LIMIT order (bonus)

```bash
# When ETHUSDT hits $2,600, place a limit buy at $2,620
python cli.py place --symbol ETHUSDT --side BUY --type STOP --qty 0.1 --price 2620 --stop-price 2600
```

### Adjust log verbosity

```bash
# Show DEBUG messages on console (file always gets DEBUG)
python cli.py --log-level DEBUG place --symbol BTCUSDT --side BUY --type MARKET --qty 0.01
```

---

## Example Output

```
────────────────────────────────────────────────────────
  ORDER REQUEST SUMMARY
────────────────────────────────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.01
────────────────────────────────────────────────────────

────────────────────────────────────────────────────────
  ORDER RESPONSE
────────────────────────────────────────────────────────
  Order ID   : 4641702892
  Client OID : x-Testnet-abc123
  Status     : FILLED
  Exec Qty   : 0.01
  Orig Qty   : 0.01
  Avg Price  : 42318.50
  Type       : MARKET
  Side       : BUY
  Time-in-Frc: GTC
────────────────────────────────────────────────────────
  ✓  Order placed successfully!
```

---

## Logging

All activity is written to `logs/trading_bot.log` (rotates at 5 MB, keeps 3 backups):

```
2025-01-15T09:12:45 | INFO     | bot.orders   | Placing order  symbol=BTCUSDT  side=BUY  type=MARKET  qty=0.01 ...
2025-01-15T09:12:46 | INFO     | bot.orders   | Order placed successfully  orderId=4641702892  status=FILLED ...
```

Console output is `INFO` level by default; use `--log-level DEBUG` to see raw request/response bodies.

---

## Assumptions

- The Binance Futures **Testnet** is used exclusively (`https://testnet.binancefuture.com`). No real funds are involved.
- Quantity precision is passed as-is from the CLI. If Binance rejects the precision (error `-1111`), reduce the decimal places to match the symbol's `stepSize` filter (visible in `GET /fapi/v1/exchangeInfo`).
- Credentials are provided via environment variables — never hard-coded.
- Python 3.9+ required (uses `from __future__ import annotations`; tested on 3.10 and 3.12).

---

## Dependencies

| Package | Version | Purpose |
|---|---|---|
| `requests` | ≥ 2.31.0 | HTTP client with retry support |
| `urllib3` | ≥ 2.0.0 | Required by `requests` |

Standard library only beyond that (`argparse`, `hmac`, `hashlib`, `logging`, `decimal`).
