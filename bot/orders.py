\
from __future__ import annotations

import logging
from dataclasses import asdict

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .client import BinanceFuturesClient, OrderResult
from .validators import OrderInput

console = Console()

def print_order_summary(order: OrderInput) -> None:
    table = Table(show_header=False, box=None)
    table.add_row("Symbol", order.symbol)
    table.add_row("Side", f"[bold {'green' if order.side == 'BUY' else 'red'}]{order.side}[/]")
    table.add_row("Type", order.order_type)
    table.add_row("Quantity", str(order.quantity))
    if order.price is not None:
        table.add_row("Price", str(order.price))
    if order.stop_price is not None:
        table.add_row("Stop Price", str(order.stop_price))
        
    panel = Panel(table, title="[cyan]Order Request Summary", border_style="cyan")
    console.print(panel)


def print_order_response(result: OrderResult) -> None:
    table = Table(show_header=False, box=None)
    table.add_row("orderId", str(result.order_id))
    
    status_color = "green" if result.status in ("NEW", "FILLED") else "yellow"
    table.add_row("status", f"[{status_color}]{result.status}[/]")
    
    table.add_row("executedQty", str(result.executed_qty))
    if result.avg_price is not None:
        table.add_row("avgPrice", str(result.avg_price))
    table.add_row("symbol", str(result.symbol))
    
    panel = Panel(table, title="[magenta]Order Response Details", border_style="magenta")
    console.print(panel)


def place_and_report(
    client: BinanceFuturesClient,
    order: OrderInput,
    logger: logging.Logger,
) -> OrderResult:
    logger.info("Validated order input: %s", asdict(order))
    print_order_summary(order)

    with console.status("[bold cyan]Submitting order...", spinner="dots"):
        result = client.place_order(
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            quantity=order.quantity,
            price=order.price,
            stop_price=order.stop_price,
        )

    print_order_response(result)
    console.print("[bold green]✔ Success: order request submitted successfully.")
    logger.info("Order placed successfully: %s", result.raw)
    return result
