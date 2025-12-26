import sys
import os
from loguru import logger


def setup_logger(log_dir="logs", rotation="10 MB", level="INFO"):
    """
    Set up the logger with the specified configuration
    
    Args:
        log_dir: Directory to store log files
        rotation: When to rotate log files
        level: Minimum log level for console output
    """
    # Create log directory if it doesn't exist
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # Configure logger
    logger.remove()  # Remove default handler
    
    # Add console handler with specified level
    logger.add(
        sys.stdout,
        level=level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
    )
    
    # Add file handler with DEBUG level
    logger.add(
        os.path.join(log_dir, "debug_{time}.log"),
        level="DEBUG",
        rotation=rotation,
        compression="zip",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"
    )
    
    # Add file handler for errors only
    logger.add(
        os.path.join(log_dir, "error_{time}.log"),
        level="ERROR",
        rotation=rotation,
        compression="zip",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}"
    )
    
    logger.info(f"Logger initialized with console level: {level}")
    
    return logger


def log_performance(name, start_time, end_time):
    """
    Log performance metrics for a specific component
    
    Args:
        name: Component name
        start_time: Start time in seconds
        end_time: End time in seconds
    """
    duration_ms = (end_time - start_time) * 1000
    logger.debug(f"Performance - {name}: {duration_ms:.2f}ms") 