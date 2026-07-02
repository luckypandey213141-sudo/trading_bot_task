import os
import sys
import re
from typing import Optional
from dotenv import load_dotenv
import questionary
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from bot.logging_config import logger
from bot.client import BinanceClient, BinanceAPIError, BinanceNetworkError
from bot.orders import place_order
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)

# Load environment variables from the current directory or parent directory
load_dotenv()

console = Console()

def print_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
    stop_price: Optional[float] = None,
    dry_run: bool = False
) -> None:
    """Prints a clean summary of the order request parameters."""
    table = Table(
        title="[bold yellow]Order Request Summary[/bold yellow]",
        show_header=False,
        title_justify="left",
        border_style="yellow"
    )
    table.add_row("Symbol", symbol)
    table.add_row("Side", f"[bold]{side}[/bold]")
    table.add_row("Order Type", order_type)
    table.add_row("Quantity", str(quantity))
    if price is not None:
        table.add_row("Price", f"${price:.2f}")
    if stop_price is not None:
        table.add_row("Stop Price (Trigger)", f"${stop_price:.2f}")
    if dry_run:
        table.add_row("Execution Mode", "[bold green]DRY-RUN (Simulated)[/bold green]")
    else:
        table.add_row("Execution Mode", "[bold red]LIVE (Binance Testnet)[/bold red]")
        
    console.print(table)
    # Log this summary to the log file as well
    logger.info(
        f"Order Request: {side} {quantity} {symbol} ({order_type}), "
        f"Price: {price}, StopPrice: {stop_price}, Dry-Run: {dry_run}"
    )

def print_success(response: dict) -> None:
    """Prints a beautiful summary of the successful order response."""
    order_id = response.get("orderId")
    status = response.get("status")
    executed_qty = response.get("executedQty", "0.00")
    
    # Binance response for avgPrice might be a string, or 0.0 if not filled yet.
    # If it is a stop-limit/limit order not filled, avgPrice might be "0.00" or missing.
    # In some Binance versions, we have 'avgPrice'. Let's read it, default to 'N/A' or '0.00'
    avg_price = response.get("avgPrice")
    if not avg_price or float(avg_price) == 0.0:
        # Fallback to limit price if set
        avg_price = response.get("price", "N/A")
        
    table = Table(
        title="[bold green]Binance API Response Details[/bold green]",
        show_header=False,
        title_justify="left",
        border_style="green"
    )
    table.add_row("Order ID", str(order_id))
    table.add_row("Status", f"[bold green]{status}[/bold green]")
    table.add_row("Executed Qty", str(executed_qty))
    table.add_row("Average/Limit Price", str(avg_price))
    
    console.print("\n")
    console.print(Panel(
        table,
        border_style="green",
        title="[bold green]SUCCESS: ORDER PLACED[/bold green]",
        expand=False
    ))
    
    # Log details
    logger.info(
        f"Order Response Success: OrderId: {order_id}, Status: {status}, "
        f"ExecutedQty: {executed_qty}, AvgPrice: {avg_price}"
    )

def print_failure(error_msg: str, code: Optional[int] = None) -> None:
    """Prints a formatted failure panel for errors."""
    err_text = f"Message: {error_msg}"
    if code is not None:
        err_text += f"\nAPI Code: {code}"
        
    console.print("\n")
    console.print(Panel(
        err_text,
        border_style="red",
        title="[bold red]FAILURE: ORDER PLACEMENT FAILED[/bold red]",
        expand=False
    ))
    # Log errors
    logger.error(f"Order Response Failure: {error_msg} (Code: {code})")


def run_interactive_wizard() -> dict:
    """Runs a step-by-step interactive CLI wizard to gather inputs with live validations."""
    console.print(Panel(
        "[bold cyan]Binance Futures Trading Bot - Order Setup Wizard[/bold cyan]\n"
        "Please fill in the details below. Press Ctrl+C to cancel at any time.",
        border_style="cyan"
    ))
    
    # 1. Symbol
    symbol = questionary.text(
        "1. Enter Trading Symbol (e.g. BTCUSDT, ETHUSDT):",
        default="BTCUSDT",
        validate=lambda val: True if re.match(r"^[A-Z0-9]{3,20}$", val.strip().upper()) else "Invalid format (must be alphanumeric, 3-20 chars)"
    ).ask()
    if symbol is None:
        sys.exit(0)
    symbol = symbol.strip().upper()
    
    # 2. Side
    side = questionary.select(
        "2. Select Order Side:",
        choices=["BUY", "SELL"]
    ).ask()
    if side is None:
        sys.exit(0)
        
    # 3. Order Type
    order_type = questionary.select(
        "3. Select Order Type:",
        choices=["MARKET", "LIMIT", "STOP_LIMIT"]
    ).ask()
    if order_type is None:
        sys.exit(0)
        
    # Helper to check if string is positive float
    def is_positive_float(val: str) -> bool:
        try:
            return float(val) > 0
        except ValueError:
            return False
            
    # 4. Quantity
    quantity_str = questionary.text(
        "4. Enter Quantity (e.g. 0.001):",
        validate=lambda val: True if is_positive_float(val) else "Must be a valid number greater than zero"
    ).ask()
    if quantity_str is None:
        sys.exit(0)
    quantity = float(quantity_str)
    
    # 5. Price (LIMIT and STOP_LIMIT)
    price = None
    if order_type in ("LIMIT", "STOP_LIMIT"):
        price_str = questionary.text(
            "5. Enter Limit Price:",
            validate=lambda val: True if is_positive_float(val) else "Must be a valid number greater than zero"
        ).ask()
        if price_str is None:
            sys.exit(0)
        price = float(price_str)
        
    # 6. Stop Price (STOP_LIMIT)
    stop_price = None
    if order_type == "STOP_LIMIT":
        stop_price_str = questionary.text(
            "6. Enter Stop (Trigger) Price:",
            validate=lambda val: True if is_positive_float(val) else "Must be a valid number greater than zero"
        ).ask()
        if stop_price_str is None:
            sys.exit(0)
        stop_price = float(stop_price_str)
        
    # 7. Execution Mode (Dry run or Live)
    mode = questionary.select(
        "7. Choose Execution Mode:",
        choices=["Dry-Run (Simulate placing order)", "Live (Send request to Binance Testnet)"]
    ).ask()
    if mode is None:
        sys.exit(0)
    dry_run = "Dry-Run" in mode
    
    return {
        "symbol": symbol,
        "side": side,
        "order_type": order_type,
        "quantity": quantity,
        "price": price,
        "stop_price": stop_price,
        "dry_run": dry_run
    }

def main():
    import argparse
    parser = argparse.ArgumentParser(
        description="Simplified Binance Futures Testnet (USDT-M) Trading Bot CLI",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("-s", "--symbol", help="Trading symbol (e.g., BTCUSDT)")
    parser.add_argument("-d", "--side", choices=["BUY", "SELL", "buy", "sell"], help="Order side")
    parser.add_argument("-t", "--type", choices=["MARKET", "LIMIT", "STOP_LIMIT", "market", "limit", "stop_limit"], help="Order type")
    parser.add_argument("-q", "--quantity", type=str, help="Order quantity")
    parser.add_argument("-p", "--price", type=str, help="Limit price (required for LIMIT, STOP_LIMIT)")
    parser.add_argument("-sp", "--stop-price", type=str, help="Stop price (required for STOP_LIMIT)")
    parser.add_argument("-i", "--interactive", action="store_true", help="Force interactive wizard mode")
    parser.add_argument("--dry-run", action="store_true", help="Validate and simulate order without hitting Binance API")
    
    args = parser.parse_args()
    
    # Determine if we should run interactive mode
    # If no parameters are passed and no interactive flag is explicitly false, or if interactive flag is true
    is_args_empty = len(sys.argv) == 1
    
    if args.interactive or is_args_empty:
        try:
            inputs = run_interactive_wizard()
        except KeyboardInterrupt:
            console.print("\n[bold red]Wizard cancelled by user.[/bold red]")
            sys.exit(0)
    else:
        # Validate arguments explicitly
        try:
            symbol = validate_symbol(args.symbol)
            side = validate_side(args.side)
            order_type = validate_order_type(args.type)
            quantity = validate_quantity(args.quantity)
            price = validate_price(args.price, order_type)
            stop_price = validate_stop_price(args.stop_price, order_type)
            dry_run = args.dry_run
            
            inputs = {
                "symbol": symbol,
                "side": side,
                "order_type": order_type,
                "quantity": quantity,
                "price": price,
                "stop_price": stop_price,
                "dry_run": dry_run
            }
        except ValueError as e:
            console.print(f"[bold red]Validation Error:[/bold red] {e}")
            logger.error(f"CLI Input Validation Failure: {e}")
            sys.exit(1)
            
    # Print the request summary
    print_summary(
        symbol=inputs["symbol"],
        side=inputs["side"],
        order_type=inputs["order_type"],
        quantity=inputs["quantity"],
        price=inputs["price"],
        stop_price=inputs["stop_price"],
        dry_run=inputs["dry_run"]
    )
    
    # Execute order
    if inputs["dry_run"]:
        # Simulate successful response
        import time
        console.print("[bold yellow]Simulating order placement...[/bold yellow]")
        time.sleep(0.5)
        
        mock_response = {
            "orderId": 888888888,
            "symbol": inputs["symbol"],
            "status": "FILLED" if inputs["order_type"] == "MARKET" else "NEW",
            "clientOrderId": "dryrun_sim_" + str(int(time.time())),
            "price": str(inputs["price"]) if inputs["price"] else "0.00",
            "avgPrice": str(inputs["price"]) if inputs["price"] else "42150.50",
            "origQty": str(inputs["quantity"]),
            "executedQty": str(inputs["quantity"]) if inputs["order_type"] == "MARKET" else "0.00",
            "cumQty": str(inputs["quantity"]) if inputs["order_type"] == "MARKET" else "0.00",
            "cumQuote": "0.00000",
            "timeInForce": "GTC" if inputs["order_type"] != "MARKET" else "GTC",
            "type": "STOP" if inputs["order_type"] == "STOP_LIMIT" else inputs["order_type"],
            "side": inputs["side"],
            "stopPrice": str(inputs["stop_price"]) if inputs["stop_price"] else "0.00",
            "updateTime": int(time.time() * 1000)
        }
        
        # Log simulated response
        logger.debug(f"API Response (MOCK): {mock_response}")
        print_success(mock_response)
        sys.exit(0)
        
    # Live execution on Testnet
    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")
    
    if not api_key or not api_secret:
        console.print(
            "\n[bold red]Error: API Key and API Secret are required for live execution.[/bold red]\n"
            "Please configure BINANCE_API_KEY and BINANCE_API_SECRET in your .env file,\n"
            "or re-run using the --dry-run option to simulate orders."
        )
        logger.error("Live execution aborted: Missing BINANCE_API_KEY or BINANCE_API_SECRET in environment.")
        sys.exit(1)
        
    client = BinanceClient(api_key=api_key, api_secret=api_secret)
    
    try:
        response = place_order(
            client=client,
            symbol=inputs["symbol"],
            side=inputs["side"],
            order_type=inputs["order_type"],
            quantity=inputs["quantity"],
            price=inputs["price"],
            stop_price=inputs["stop_price"]
        )
        print_success(response)
    except BinanceAPIError as e:
        print_failure(str(e), code=e.code)
    except BinanceNetworkError as e:
        print_failure(f"Network error occurred: {e}")
    except Exception as e:
        print_failure(f"An unexpected error occurred: {e}")

if __name__ == "__main__":
    main()
