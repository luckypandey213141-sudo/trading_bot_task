import re
from typing import Optional

def validate_symbol(symbol: str) -> str:
    """Validates the trading symbol (e.g. BTCUSDT)."""
    if not symbol:
        raise ValueError("Symbol cannot be empty.")
    symbol = symbol.strip().upper()
    if not re.match(r"^[A-Z0-9]{3,20}$", symbol):
        raise ValueError(f"Invalid symbol format: '{symbol}'. Must be alphanumeric (3-20 chars).")
    return symbol

def validate_side(side: str) -> str:
    """Validates trade side (BUY or SELL)."""
    if not side:
        raise ValueError("Side cannot be empty.")
    side = side.strip().upper()
    if side not in ("BUY", "SELL"):
        raise ValueError(f"Invalid side: '{side}'. Must be BUY or SELL.")
    return side

def validate_order_type(order_type: str) -> str:
    """Validates order type (MARKET, LIMIT, or STOP_LIMIT)."""
    if not order_type:
        raise ValueError("Order type cannot be empty.")
    order_type = order_type.strip().upper()
    valid_types = ("MARKET", "LIMIT", "STOP_LIMIT")
    if order_type not in valid_types:
        raise ValueError(f"Invalid order type: '{order_type}'. Must be one of: {', '.join(valid_types)}.")
    return order_type

def validate_quantity(quantity: str) -> float:
    """Validates order quantity is a positive number."""
    try:
        qty = float(quantity)
    except (ValueError, TypeError):
        raise ValueError(f"Quantity must be a valid number, got '{quantity}'.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than zero, got {qty}.")
    return qty

def validate_price(price: Optional[str], order_type: str) -> Optional[float]:
    """Validates order price (required for LIMIT and STOP_LIMIT)."""
    if order_type in ("LIMIT", "STOP_LIMIT"):
        if price is None or str(price).strip() == "":
            raise ValueError(f"Price is required for order type '{order_type}'.")
        try:
            val = float(price)
        except ValueError:
            raise ValueError(f"Price must be a valid number, got '{price}'.")
        if val <= 0:
            raise ValueError(f"Price must be greater than zero, got {val}.")
        return val
    return None

def validate_stop_price(stop_price: Optional[str], order_type: str) -> Optional[float]:
    """Validates stop price (required for STOP_LIMIT)."""
    if order_type == "STOP_LIMIT":
        if stop_price is None or str(stop_price).strip() == "":
            raise ValueError("Stop price is required for STOP_LIMIT order type.")
        try:
            val = float(stop_price)
        except ValueError:
            raise ValueError(f"Stop price must be a valid number, got '{stop_price}'.")
        if val <= 0:
            raise ValueError(f"Stop price must be greater than zero, got {val}.")
        return val
    return None
