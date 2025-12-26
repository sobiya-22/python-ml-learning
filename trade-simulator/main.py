import asyncio
import sys
import os
import signal
import time
from PyQt6.QtWidgets import QApplication, QMessageBox
from loguru import logger

from src.utils.logging_utils import setup_logger
from src.simulator import TradeSimulator
from src.ui.main_window import MainWindow


async def main():
    """Main application entry point"""
    # Set up logging
    setup_logger(level="DEBUG")  # Increase default log level for debugging
    
    logger.info("Starting Trade Simulator application")
    
    # Create simulator
    simulator = TradeSimulator()
    
    # Start simulator with retry logic
    max_retries = 3
    for attempt in range(1, max_retries + 1):
        logger.info(f"Connecting to WebSocket (attempt {attempt}/{max_retries})...")
        if await simulator.start():
            logger.info("Successfully connected to WebSocket")
            break
        elif attempt < max_retries:
            logger.warning(f"Connection attempt {attempt} failed, retrying in 3 seconds...")
            await asyncio.sleep(3)
        else:
            logger.error("All connection attempts failed")
            # Continue with app launch but show warning to user
    
    # Create and show UI
    app = QApplication(sys.argv)
    window = MainWindow(simulator)
    
    # Show connection warning if needed
    if not simulator.connected:
        QMessageBox.warning(
            window,
            "Connection Error",
            "Failed to connect to the WebSocket server. "
            "Please check your internet connection and VPN status, then restart the application."
        )
    
    window.show()
    
    # Set up signal handlers for clean shutdown
    def signal_handler(sig, frame):
        logger.info(f"Received signal {sig}, shutting down...")
        asyncio.create_task(shutdown(simulator))
    
    # Register signal handlers
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, signal_handler)
    
    # Run event loop until application exits
    exit_code = app.exec()
    
    # Clean up
    await shutdown(simulator)
    
    return exit_code


async def shutdown(simulator):
    """Perform clean shutdown"""
    logger.info("Shutting down simulator...")
    try:
        await simulator.stop()
        logger.info("Shutdown complete")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")


if __name__ == "__main__":
    # Windows specific event loop policy
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    # Use asyncio.run to run the main coroutine
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Application terminated by user")
    except Exception as e:
        logger.exception(f"Unhandled exception: {e}")
    finally:
        logger.info("Application exited") 