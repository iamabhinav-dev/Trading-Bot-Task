"""
Input validators for CLI arguments.

Every function raises ``ValueError`` with a human-readable message
on failure so the CLI layer can catch it and exit cleanly.
"""

from typing import Optional

VALID_SIDES = ("BUY", "SELL")
VALID_ORDER_TYPES = ("MARKET", "LIMIT")


def validate_symbol(symbol: str) -> str:
    """Return the symbol upper-cased, or raise on empty input."""
    if not symbol or not symbol.strip():
        raise ValueError("Symbol must not be empty (e.g. BTCUSDT).")
    cleaned = symbol.strip().upper()
    if not cleaned.isalnum():
        raise ValueError(f"Symbol must be alphanumeric, got: '{symbol}'.")
    return cleaned


def validate_side(side: str) -> str:
    """Return normalised side (BUY / SELL)."""
    normalised = side.strip().upper()
    if normalised not in VALID_SIDES:
        raise ValueError(
            f"Side must be one of {VALID_SIDES}, got: '{side}'."
        )
    return normalised


def validate_order_type(order_type: str) -> str:
    """Return normalised order type (MARKET / LIMIT)."""
    normalised = order_type.strip().upper()
    if normalised not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Order type must be one of {VALID_ORDER_TYPES}, got: '{order_type}'."
        )
    return normalised


def validate_quantity(quantity: str | float) -> float:
    """Parse and validate quantity as a positive number."""
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(f"Quantity must be a number, got: '{quantity}'.")
    if qty <= 0:
        raise ValueError(f"Quantity must be positive, got: {qty}.")
    return qty


def validate_price(price: Optional[str | float], order_type: str) -> Optional[float]:
    """Validate price: required & positive for LIMIT; ignored for MARKET."""
    if order_type == "LIMIT":
        if price is None:
            raise ValueError("Price is required for LIMIT orders.")
        try:
            p = float(price)
        except (TypeError, ValueError):
            raise ValueError(f"Price must be a number, got: '{price}'.")
        if p <= 0:
            raise ValueError(f"Price must be positive, got: {p}.")
        return p
    # For MARKET orders, price is not needed
    return None


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: Optional[str | float] = None,
) -> dict:
    """Run all validators and return a cleaned parameter dict.

    Raises ``ValueError`` with a descriptive message on the first
    validation failure.
    """
    clean_type = validate_order_type(order_type)
    return {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": clean_type,
        "quantity": validate_quantity(quantity),
        "price": validate_price(price, clean_type),
    }
