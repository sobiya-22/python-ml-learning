import asyncio
import json
from loguru import logger

from src.data.websocket_client import OrderbookWebSocketClient
from src.data.orderbook import Orderbook
from src.utils.logging_utils import setup_logger


async def process_orderbook_update(data):
    """Process an orderbook update from WebSocket"""
    print(f"Received update from {data.get('exchange')}, {data.get('symbol')}")
    print(f"Timestamp: {data.get('timestamp')}")
    print(f"Top ask: {data.get('asks', [])[0] if data.get('asks') else 'N/A'}")
    print(f"Top bid: {data.get('bids', [])[0] if data.get('bids') else 'N/A'}")
    print("-" * 50)


async def main():
    """Test WebSocket connection"""
    # Set up logging
    setup_logger()
    logger.info("Starting WebSocket test")
    
    # Create WebSocket client
    client = OrderbookWebSocketClient(process_orderbook_update, "BTC-USDT-SWAP", "okx")
    
    # Connect to WebSocket
    if await client.connect():
        logger.info("Connected to WebSocket")
        
        # Start receiving data
        asyncio.create_task(client.receive_data())
        
        # Run for 30 seconds
        await asyncio.sleep(30)
        
        # Disconnect
        await client.disconnect()
    else:
        logger.error("Failed to connect to WebSocket")
    
    logger.info("Test completed")


if __name__ == "__main__":
    # Windows specific event loop policy
    import sys
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    # Run the test
    asyncio.run(main()) 