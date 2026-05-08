from __future__ import annotations

import os
import sys
from typing import Optional

import typer
import questionary
from dotenv import load_dotenv
from rich.console import Console

from bot.client import BinanceAPIError, BinanceFuturesClient, BinanceNetworkError
from bot.logging_config import setup_logging
from bot.orders import place_and_report
from bot.validators import (
    OrderInput,
    ValidationError,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_symbol,
    parse_positive_decimal,
)

# Load env vars
load_dotenv()

app = typer.Typer(
    help="Place MARKET, LIMIT, and STOP_MARKET orders on Binance Futures Testnet (USDT-M).",
    add_completion=False,
)
console = Console()

@app.command()
def place_order(
    symbol: Optional[str] = typer.Option(None, "--symbol", "-s", help="Trading pair symbol (e.g., BTCUSDT)"),
    side: Optional[str] = typer.Option(None, "--side", help="BUY or SELL"),
    order_type: Optional[str] = typer.Option(None, "--type", "-t", help="MARKET, LIMIT, or STOP_MARKET"),
    quantity: Optional[str] = typer.Option(None, "--quantity", "-q", help="Order quantity"),
    price: Optional[str] = typer.Option(None, "--price", "-p", help="Required for LIMIT orders"),
    stop_price: Optional[str] = typer.Option(None, "--stop-price", help="Required for STOP_MARKET orders"),
    base_url: str = typer.Option(
        os.getenv("BINANCE_FUTURES_BASE_URL", "https://testnet.binancefuture.com"),
        "--base-url",
        help="Binance Futures base URL"
    ),
    api_key: str = typer.Option(
        os.getenv("BINANCE_API_KEY", ""),
        "--api-key",
        help="Binance API key (or set BINANCE_API_KEY env var)"
    ),
    api_secret: str = typer.Option(
        os.getenv("BINANCE_API_SECRET", ""),
        "--api-secret",
        help="Binance API secret (or set BINANCE_API_SECRET env var)"
    ),
    log_file: str = typer.Option("logs/trading_bot.log", "--log-file", help="Path to the log file"),
):
    """
    Interactively or directly place an order on Binance Futures Testnet.
    """
    logger = setup_logging(log_file)

    try:
        # Interactive Prompts if missing
        if not symbol:
            symbol = questionary.text("Enter trading symbol (e.g. BTCUSDT):").ask()
        symbol = validate_symbol(symbol)

        if not side:
            side = questionary.select(
                "Select order side:",
                choices=["BUY", "SELL"]
            ).ask()
        side = validate_side(side)

        if not order_type:
            order_type = questionary.select(
                "Select order type:",
                choices=["MARKET", "LIMIT", "STOP_MARKET"]
            ).ask()
        order_type = validate_order_type(order_type)

        if not quantity:
            quantity = questionary.text("Enter quantity:").ask()
        quantity_dec = validate_quantity(quantity)

        price_dec = validate_price(price)
        if order_type == "LIMIT" and price_dec is None:
            ans = questionary.text("Enter limit price:").ask()
            price_dec = validate_price(ans)
            if price_dec is None:
                raise ValidationError("Price is required for LIMIT orders.")
                
        if order_type == "MARKET" and price_dec is not None:
            logger.info("Price supplied for MARKET order will be ignored.")
            
        stop_price_dec = validate_price(stop_price)
        if order_type == "STOP_MARKET" and stop_price_dec is None:
            ans = questionary.text("Enter stop price:").ask()
            stop_price_dec = validate_price(ans)
            if stop_price_dec is None:
                raise ValidationError("Stop Price is required for STOP_MARKET orders.")

        if not api_key or not api_secret:
            raise ValidationError(
                "API credentials are required. Set BINANCE_API_KEY and BINANCE_API_SECRET "
                "or pass --api-key and --api-secret."
            )

        order = OrderInput(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity_dec,
            price=price_dec,
            stop_price=stop_price_dec,
        )

        client = BinanceFuturesClient(
            api_key=api_key,
            api_secret=api_secret,
            base_url=base_url,
            logger=logger,
        )

        place_and_report(client, order, logger)

    except ValidationError as exc:
        logger.error("Validation error: %s", exc)
        console.print(f"[bold red]Validation Error:[/] {exc}")
        sys.exit(2)
    except (BinanceAPIError, BinanceNetworkError) as exc:
        logger.error("Binance request failed: %s", exc)
        console.print(f"[bold red]Binance Error:[/] {exc}")
        sys.exit(1)
    except KeyboardInterrupt:
        logger.warning("Interrupted by user.")
        console.print("[yellow]Cancelled by user.[/]")
        sys.exit(130)


if __name__ == "__main__":
    app()
