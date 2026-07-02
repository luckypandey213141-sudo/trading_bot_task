import logging
import sys

def setup_logging():
    """Sets up dual logging: DEBUG to trading_bot.log file, and INFO to console."""
    log_file = "trading_bot.log"
    
    logger = logging.getLogger("trading_bot")
    logger.setLevel(logging.DEBUG)
    
    # Prevent duplicate handlers if imported multiple times
    if logger.handlers:
        return logger
        
    # File handler for detailed debug/trace logging
    file_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s'
    )
    try:
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
    except Exception as e:
        print(f"Warning: Could not create log file: {e}", file=sys.stderr)
        
    # Console handler for clean execution feedback
    console_formatter = logging.Formatter('%(message)s')
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(console_formatter)
    
    logger.addHandler(console_handler)
    return logger

# Initialize logger instance
logger = setup_logging()
