from typing import Optional
from bot.client import BinanceClient
from bot.logging_config import logger

def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
    time_in_force: str = "GTC"
) -> dict:
    """
    Formulates and executes the API request to place a futures order.
    
    Order types mapped:
    - MARKET: Places a MARKET order.
    - LIMIT: Places a LIMIT order (requires price, sets timeInForce).
    - STOP_LIMIT: Places a STOP (Stop-Limit) order (requires price, stopPrice, timeInForce).
    """
    path = "/fapi/v1/order"
    
    params = {
        "symbol": symbol,
        "side": side,
        "quantity": quantity,
    }
    
    if order_type == "MARKET":
        params["type"] = "MARKET"
    elif order_type == "LIMIT":
        params["type"] = "LIMIT"
        params["price"] = price
        params["timeInForce"] = time_in_force
    elif order_type == "STOP_LIMIT":
        # Binance Futures uses 'STOP' for stop-limit orders
        params["type"] = "STOP"
        params["price"] = price
        params["stopPrice"] = stop_price
        params["timeInForce"] = time_in_force
    else:
        raise ValueError(f"Unsupported order type: {order_type}")
        
    logger.info(f"Submitting Order -> {side} {quantity} {symbol} ({order_type})")
    if price:
        logger.info(f"  Price: {price}")
    if stop_price:
        logger.info(f"  Stop Price: {stop_price}")
        
    # Synchronize time before executing signed order request
    client.sync_time()
    
    # Execute signed POST request
    response = client.request("POST", path, params=params, signed=True)
    return response
