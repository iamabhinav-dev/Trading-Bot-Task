"""
Order placement logic.

Bridges the CLI layer and the Binance API client, providing a
clean interface for placing market and limit orders with
rich-formatted output and structured logging.
"""

import logging
from typing import Any, Dict, Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from bot.client import BinanceClient

logger = logging.getLogger("trading_bot.orders")
console = Console()


def format_order_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float],
) -> Table:
    """Build a rich Table summarising the order request."""
    table = Table(
        title="Order Request",
        show_header=True,
        header_style="bold cyan",
        border_style="cyan",
    )
    table.add_column("Field", style="bold")
    table.add_column("Value")

    table.add_row("Symbol", symbol)
    table.add_row("Side", f"[green]{side}[/green]" if side == "BUY" else f"[red]{side}[/red]")
    table.add_row("Type", order_type)
    table.add_row("Quantity", str(quantity))
    if price is not None:
        table.add_row("Price", str(price))

    return table


def format_order_response(response: Dict[str, Any]) -> Table:
    """Build a rich Table with key fields from the Binance response."""
    table = Table(
        title="Order Response",
        show_header=True,
        header_style="bold green",
        border_style="green",
    )
    table.add_column("Field", style="bold")
    table.add_column("Value")

    fields = [
        ("Order ID", "orderId"),
        ("Status", "status"),
        ("Side", "side"),
        ("Type", "type"),
        ("Executed Qty", "executedQty"),
        ("Avg Price", "avgPrice"),
    ]
    for label, key in fields:
        table.add_row(label, str(response.get(key, "N/A")))

    return table


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
) -> Dict[str, Any]:
    """Validate, send, and report an order.

    Parameters
    ----------
    client : BinanceClient
        An authenticated Binance API client.
    symbol : str
        Trading pair (e.g. ``BTCUSDT``).
    side : str
        ``BUY`` or ``SELL``.
    order_type : str
        ``MARKET`` or ``LIMIT``.
    quantity : float
        Order quantity.
    price : float, optional
        Required for LIMIT orders.

    Returns
    -------
    dict
        The raw Binance API response.
    """
    # --- Log & display request summary ---
    logger.info(
        "Placing %s %s order: %s %s @ %s",
        side, order_type, quantity, symbol, price or "MARKET",
    )
    console.print()
    console.print(format_order_summary(symbol, side, order_type, quantity, price))

    # --- Build params ---
    params: Dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": quantity,
    }

    if order_type == "LIMIT":
        params["price"] = price
        params["timeInForce"] = "GTC"

    # --- Place the order ---
    try:
        response = client.place_order(**params)
    except Exception as exc:
        logger.error("Order FAILED: %s", exc)
        console.print(
            Panel(
                f"[bold red]Order Failed[/bold red]\n{exc}",
                border_style="red",
            )
        )
        raise

    # --- Log & display response ---
    logger.info(
        "Order placed: id=%s status=%s executedQty=%s avgPrice=%s",
        response.get("orderId"),
        response.get("status"),
        response.get("executedQty"),
        response.get("avgPrice"),
    )
    console.print()
    console.print(format_order_response(response))
    console.print()
    console.print(
        Panel(
            f"[bold green]Order placed successfully![/bold green]\n"
            f"Order ID: [cyan]{response.get('orderId')}[/cyan]",
            border_style="green",
            title="[green]SUCCESS[/green]",
        )
    )

    return response
