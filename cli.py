#!/usr/bin/env python3
"""
CLI entry point for the Binance Futures Testnet trading bot.

Supports two modes:
  1. Direct CLI:    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
  2. Interactive:   python cli.py --interactive
"""

import argparse
import os
import sys

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, FloatPrompt, Prompt

from bot.client import BinanceAPIError, BinanceClient
from bot.logging_config import setup_logging
from bot.orders import place_order
from bot.validators import (
    VALID_ORDER_TYPES,
    VALID_SIDES,
    validate_all,
)

console = Console()


# ──────────────────────────────────────────────────────────────
# Argument parser
# ──────────────────────────────────────────────────────────────


def build_parser() -> argparse.ArgumentParser:
    """Create and return the argument parser."""
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Place orders on Binance Futures Testnet (USDT-M).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01\n"
            "  python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.5 --price 2500\n"
            "  python cli.py --interactive\n"
        ),
    )
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Launch interactive guided mode",
    )
    parser.add_argument(
        "--symbol",
        help="Trading pair symbol (e.g. BTCUSDT)",
    )
    parser.add_argument(
        "--side",
        choices=["BUY", "SELL"],
        help="Order side: BUY or SELL",
    )
    parser.add_argument(
        "--type",
        dest="order_type",
        choices=["MARKET", "LIMIT"],
        help="Order type: MARKET or LIMIT",
    )
    parser.add_argument(
        "--quantity",
        type=float,
        help="Order quantity (positive number)",
    )
    parser.add_argument(
        "--price",
        type=float,
        default=None,
        help="Order price (required for LIMIT orders)",
    )
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Ask for confirmation before placing the order",
    )
    return parser


# ──────────────────────────────────────────────────────────────
# Interactive mode
# ──────────────────────────────────────────────────────────────


def _prompt_with_validation(prompt_text: str, validator, **kwargs):
    """Prompt the user repeatedly until input passes validation."""
    while True:
        value = Prompt.ask(prompt_text, **kwargs)
        try:
            return validator(value)
        except ValueError as exc:
            console.print(f"  [bold red]✗[/bold red] {exc}")


def interactive_mode(client: BinanceClient, logger) -> None:
    """Run the bot in interactive guided mode."""
    console.print()
    console.print(
        Panel(
            "[bold cyan]Binance Futures Testnet — Trading Bot[/bold cyan]\n"
            "[dim]Interactive Mode • Type your order details below[/dim]",
            border_style="cyan",
            padding=(1, 2),
        )
    )

    while True:
        console.print()
        console.print("[bold]── New Order ──[/bold]")
        console.print()

        # Symbol
        symbol = _prompt_with_validation(
            "  [cyan]Symbol[/cyan] (e.g. BTCUSDT)",
            lambda s: __import__("bot.validators", fromlist=["validate_symbol"]).validate_symbol(s),
        )

        # Side
        side = Prompt.ask(
            "  [cyan]Side[/cyan]",
            choices=list(VALID_SIDES),
            default="BUY",
        )

        # Order type
        order_type = Prompt.ask(
            "  [cyan]Order Type[/cyan]",
            choices=list(VALID_ORDER_TYPES),
            default="MARKET",
        )

        # Quantity
        quantity = FloatPrompt.ask("  [cyan]Quantity[/cyan]")
        while quantity <= 0:
            console.print("  [bold red]✗[/bold red] Quantity must be positive.")
            quantity = FloatPrompt.ask("  [cyan]Quantity[/cyan]")

        # Price (only for LIMIT)
        price = None
        if order_type == "LIMIT":
            price = FloatPrompt.ask("  [cyan]Price[/cyan]")
            while price <= 0:
                console.print("  [bold red]✗[/bold red] Price must be positive.")
                price = FloatPrompt.ask("  [cyan]Price[/cyan]")

        # Confirmation
        console.print()
        side_color = "green" if side == "BUY" else "red"
        console.print(
            f"  → [{side_color}]{side}[/{side_color}] {order_type} "
            f"[bold]{quantity}[/bold] {symbol}"
            + (f" @ [bold]{price}[/bold]" if price else "")
        )
        console.print()

        if not Confirm.ask("  [yellow]Place this order?[/yellow]", default=True):
            console.print("  [dim]Order cancelled.[/dim]")
        else:
            try:
                place_order(
                    client=client,
                    symbol=symbol,
                    side=side,
                    order_type=order_type,
                    quantity=quantity,
                    price=price,
                )
            except BinanceAPIError as exc:
                console.print(f"\n  [bold red]ERROR - Binance API error:[/bold red] {exc}")
            except Exception as exc:
                console.print(f"\n  [bold red]ERROR - Unexpected error:[/bold red] {exc}")

        # Continue?
        console.print()
        if not Confirm.ask("  [cyan]Place another order?[/cyan]", default=False):
            console.print(
                Panel(
                    "[bold cyan]Goodbye![/bold cyan]\n"
                    "[dim]Check logs/trading_bot.log for full details.[/dim]",
                    border_style="cyan",
                )
            )
            break


# ──────────────────────────────────────────────────────────────
# Main
# ──────────────────────────────────────────────────────────────


def _load_client(logger) -> BinanceClient:
    """Load API credentials and return a BinanceClient."""
    api_key = os.getenv("BINANCE_TESTNET_API_KEY")
    api_secret = os.getenv("BINANCE_TESTNET_API_SECRET")

    if not api_key or not api_secret:
        logger.error(
            "API credentials not found. "
            "Copy .env.example to .env and fill in your testnet keys."
        )
        console.print(
            Panel(
                "[bold red]Missing API credentials[/bold red]\n\n"
                "1. Copy [cyan].env.example[/cyan] → [cyan].env[/cyan]\n"
                "2. Add your Binance Futures Testnet API key and secret\n"
                "3. Get keys at [link=https://testnet.binancefuture.com]testnet.binancefuture.com[/link]",
                border_style="red",
                title="Configuration Error",
            )
        )
        sys.exit(1)

    return BinanceClient(api_key=api_key, api_secret=api_secret)


def main() -> None:
    """Parse arguments, validate, and place the order."""
    # --- Load environment variables ---
    load_dotenv()

    # --- Initialise logging ---
    logger = setup_logging()

    # --- Parse CLI arguments ---
    parser = build_parser()
    args = parser.parse_args()

    # --- Interactive mode ---
    if args.interactive:
        client = _load_client(logger)
        interactive_mode(client, logger)
        return

    # --- Direct mode: validate required args ---
    if not all([args.symbol, args.side, args.order_type, args.quantity]):
        console.print(
            "[bold red]Error:[/bold red] --symbol, --side, --type, and --quantity "
            "are required in direct mode.\n"
            "Use [cyan]--interactive[/cyan] for guided mode, "
            "or [cyan]--help[/cyan] for usage info."
        )
        sys.exit(1)

    # --- Validate inputs ---
    try:
        params = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
        )
    except ValueError as exc:
        logger.error("Validation error: %s", exc)
        console.print(f"[bold red]Validation error:[/bold red] {exc}")
        sys.exit(1)

    # --- Confirmation (if --confirm flag is set) ---
    if args.confirm:
        side_color = "green" if params["side"] == "BUY" else "red"
        console.print(
            f"\n  → [{side_color}]{params['side']}[/{side_color}] {params['order_type']} "
            f"[bold]{params['quantity']}[/bold] {params['symbol']}"
            + (f" @ [bold]{params['price']}[/bold]" if params["price"] else "")
        )
        if not Confirm.ask("\n  [yellow]Place this order?[/yellow]", default=True):
            console.print("  [dim]Order cancelled.[/dim]")
            return

    # --- Create client and place order ---
    client = _load_client(logger)
    try:
        place_order(
            client=client,
            symbol=params["symbol"],
            side=params["side"],
            order_type=params["order_type"],
            quantity=params["quantity"],
            price=params["price"],
        )
    except BinanceAPIError as exc:
        logger.error("Binance API error: %s", exc)
        sys.exit(1)
    except Exception as exc:
        logger.error("Unexpected error: %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
