# Binance Futures Testnet Trading Bot

A structured Python 3.x Command Line Interface (CLI) application for placing orders on the **Binance Futures Testnet (USDT-M)**.

This bot features robust custom HTTP signature logic, local clock synchronization with the Binance server, input validation, dual console/file logging, a simulated dry-run mode, and an interactive CLI setup wizard.

---

## Features

- **Standard Order Types**: MARKET and LIMIT order support for BUY and SELL.
- **Bonus Order Type**: STOP_LIMIT order execution.
- **Enhanced CLI UX (Bonus)**: Step-by-step interactive wizard that guides you through order entry if no parameters are provided.
- **Safe Dry-Run Mode**: Use the `--dry-run` flag to fully validate inputs and simulate successful order placement without active API keys or testnet accounts.
- **Time Offset Synchronization**: Auto-synchronizes local client time with Binance Futures server time to prevent local clock drift issues (`recvWindow` errors).
- **Comprehensive Logging**: Saves all outgoing API requests, URL params, payloads, HTTP responses, and failures in `trading_bot.log`.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # HTTP signature creation & REST communication wrapper
│   ├── orders.py          # High-level order placement services
│   ├── validators.py      # Argument validator logic
│   ├── logging_config.py  # Dual console and file logger setup
│   └── cli.py             # CLI parser and Interactive Prompt wizard
├── .env.example           # Template for environment configuration
├── .env                   # Configuration file (key/secret storage)
├── requirements.txt       # Dependencies
└── README.md              # Documentation
```

---

## Setup Steps

### 1. Prerequisites
Ensure you have **Python 3.x** installed. You can verify this by running:
```bash
python --version
```

### 2. Installation
Clone or copy the directory and install dependencies:
```bash
pip install -r requirements.txt
```

### 3. API Credentials Configuration
1. Register and sign in at the [Binance Futures Testnet](https://testnet.binancefuture.com) website.
2. Generate your API Key and API Secret.
3. Open the `.env` file in the root of the project and add your credentials:
   ```env
   BINANCE_API_KEY=your_binance_testnet_api_key
   BINANCE_API_SECRET=your_binance_testnet_api_secret
   ```

---

## How to Run Examples

### 1. Interactive Wizard Mode (Enhanced CLI UX)
Simply run the CLI without any arguments to launch the step-by-step setup wizard:
```bash
python -m bot.cli
```
This guides you through selecting symbols, entering quantities, and choosing between a Dry-Run or Live order placement.

### 2. Command Line Arguments Mode
You can specify details directly using flags.

#### MARKET Order (Dry-Run / Simulated)
```bash
python -m bot.cli --dry-run --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

#### LIMIT Order (Dry-Run / Simulated)
```bash
python -m bot.cli --dry-run --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.05 --price 3500.50
```

#### STOP_LIMIT Order (Bonus Type, Dry-Run / Simulated)
```bash
python -m bot.cli --dry-run --symbol SOLUSDT --side BUY --type STOP_LIMIT --quantity 1.0 --price 145.00 --stop-price 144.00
```

#### LIVE Order Placement (Requires .env values)
Omit the `--dry-run` flag to execute live trades on the Binance Testnet:
```bash
python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.002
```

---

## Log Output
All commands automatically write details to `trading_bot.log` in the root folder.
Example log contents:
```log
2026-07-02 17:07:24,287 - INFO - [cli.py:59] - Order Request: BUY 0.001 BTCUSDT (MARKET), Price: None, StopPrice: None, Dry-Run: True
2026-07-02 17:07:24,797 - DEBUG - [cli.py:300] - API Response (MOCK): {'orderId': 888888888, 'symbol': 'BTCUSDT', ...}
2026-07-02 17:07:24,802 - INFO - [cli.py:98] - Order Response Success: OrderId: 888888888, Status: FILLED, ExecutedQty: 0.001, AvgPrice: 42150.50
```

---

## Architectural Assumptions

1. **One-Way Position Mode**: We assume the Binance Futures account is configured in **One-Way Mode** (default). Thus, `positionSide` parameter is omitted to fallback on `BOTH`.
2. **Standard Time-in-Force**: Limit and Stop-Limit orders default to `GTC` (Good 'Til Cancelled).
3. **Symbol Suffixes**: Symbols are expected to represent USDT-M futures pairs (typically ending in `USDT` e.g., `BTCUSDT`).

---

## Future Upgrades & Enhancements

If you want to upgrade the capabilities of this bot, consider implementing the following features:

### 1. Dynamic ExchangeInfo and Lot Size Filters
- **What**: Query the `GET /fapi/v1/exchangeInfo` endpoint on startup.
- **Why**: Binance enforces rules for every asset pair, including minimum order values (`minNotional`), price decimals (`tickSize`), and quantity decimals (`stepSize`). Dynamically formatting prices and quantities to match these rules prevents exchange rejection errors before orders are sent.

### 2. Auto Bracket Orders (TP/SL)
- **What**: Automatically place paired Stop-Loss (`STOP_MARKET`) and Take-Profit (`TAKE_PROFIT_MARKET`) orders upon entering a primary position.
- **Why**: Essential for risk management, protecting traders from sudden adverse market movements without manual intervention.

### 3. WebSocket Real-time Streams
- **What**: Integrate the Binance WebSocket API (`wss://fstream.binance.com`) using an asynchronous library (e.g. `websockets` or `asyncio`).
- **Why**: Allows streaming real-time mark prices, order book updates, account balances, and order updates instantly without polling REST endpoints.

### 4. Advanced Algorithmic Strategies (TWAP, Grid, OCO)
- **What**: Add support for:
  - **TWAP (Time-Weighted Average Price)**: Executes trades over a period to minimize market impact.
  - **Grid Trading**: Places buy and sell orders at regular intervals.
  - **OCO (One-Cancels-the-Other)**: Links a stop and limit order so that when one executes, the other is automatically cancelled.

### 5. Persistent Order Database
- **What**: Integrate a lightweight database (e.g., SQLite or PostgreSQL).
- **Why**: To keep track of all historical submissions, fees, trade logs, and metrics for historical performance analysis.

### 6. Web Dashboard UI
- **What**: Build a web dashboard (e.g., using Streamlit or React with FastAPI).
- **Why**: Provides a visual workspace showing active positions, unrealized PnL, leverage ratios, and an interactive chart for traders who prefer visual controls over terminal interfaces.
