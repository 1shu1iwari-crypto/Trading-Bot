\
# Binance Futures Testnet Trading Bot

A small Python CLI app for placing **MARKET** and **LIMIT** orders on **Binance USDⓈ-M Futures Testnet** with structured code, logging, and error handling.

## What this project does

- Places **MARKET** and **LIMIT** orders
- Supports **BUY** and **SELL**
- Validates CLI input
- Logs requests, responses, and errors to a file
- Separates client/API logic from CLI logic

## Important note about the testnet URL

Your task asked for:

`https://testnet.binancefuture.com`

Binance’s current public USDⓈ-M Futures docs also show a testnet REST base URL of `https://demo-fapi.binance.com`. To keep the project usable in either case, the base URL is configurable through `--base-url` or `BINANCE_FUTURES_BASE_URL`. The code defaults to the URL from your prompt.

## Project structure

```text
trading_bot/
  bot/
    __init__.py
    client.py
    orders.py
    validators.py
    logging_config.py
  cli.py
  requirements.txt
  .env.example
  logs/
    market_order.log
    limit_order.log
```

## Setup

1. Create and activate a Binance Futures Testnet account.
2. Generate API credentials.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Set environment variables:

```bash
export BINANCE_API_KEY="your_key"
export BINANCE_API_SECRET="your_secret"
export BINANCE_FUTURES_BASE_URL="https://testnet.binancefuture.com"
```

On Windows PowerShell:

```powershell
$env:BINANCE_API_KEY="your_key"
$env:BINANCE_API_SECRET="your_secret"
$env:BINANCE_FUTURES_BASE_URL="https://testnet.binancefuture.com"
```

## Run examples

### MARKET order

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### LIMIT order

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000
```

Run the commands from the `trading_bot/` folder so the local `bot/` package is on the Python path.

## Output

The app prints:

- order request summary
- order response details
- success/failure message

## Logging

Logs are written to:

```text
logs/trading_bot.log
```

The repository also includes two sample log files:

- `logs/market_order.log`
- `logs/limit_order.log`

These are example log outputs to show the expected structure. When you run the app with real testnet credentials, new entries will be appended to the main log file.

## Assumptions

- This version is for **USDT-M Futures** only.
- LIMIT orders use `timeInForce=GTC`.
- API credentials are for Binance Futures Testnet, not live trading.
- Quantity and price are passed as decimals, but exchange-side precision filters are not auto-rounded in this minimal version.

## Notes

If Binance rejects an order because of symbol rules, precision, leverage, margin, or account mode, the error will be logged and returned clearly in the CLI output.
