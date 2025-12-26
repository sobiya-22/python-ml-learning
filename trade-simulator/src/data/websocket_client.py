import asyncio
import json
import time
from typing import Callable, Dict, List, Optional, Tuple

import websockets
from loguru import logger


class OrderbookWebSocketClient:
    def __init__(self, callback: Callable, symbol: str = "BTC-USDT-SWAP", exchange: str = "okx"):
        """
        Initialize the WebSocket client for L2 orderbook data
        
        Args:
            callback: Function to call when new data is received
            symbol: Trading pair symbol
            exchange: Exchange name (lowercase)
        """
        self.callback = callback
        self.symbol = symbol
        self.exchange = exchange
        self.ws_url = f"wss://ws.gomarket-cpp.goquant.io/ws/l2-orderbook/{exchange}/{symbol}"
        self.ws = None
        self.running = False
        self.last_receive_time = 0
        self.processing_times = []

    async def connect(self):
        """
        Connect to the WebSocket server
        
        Returns:
            bool: True if connection was successful, False otherwise
        """
        logger.info(f"Connecting to {self.ws_url}")
        try:
            # Set timeout for connection attempt
            self.ws = await asyncio.wait_for(
                websockets.connect(self.ws_url),
                timeout=10.0  # 10 second timeout
            )
            self.running = True
            logger.info("Connected to WebSocket server")
            return True
        except asyncio.TimeoutError:
            logger.error("Connection timed out after 10 seconds")
            return False
        except Exception as e:
            logger.error(f"Failed to connect: {str(e)}")
            return False

    async def receive_data(self):
        """Receive and process data from WebSocket"""
        if not self.ws:
            logger.error("WebSocket not connected")
            return
        
        logger.info(f"Starting to receive data for {self.exchange} {self.symbol}")
        
        # Set up keep-alive logic
        last_activity = time.time()
        keep_alive_interval = 30  # 30 seconds
        
        while self.running:
            try:
                # Use wait_for with timeout to detect stalled connections
                message = await asyncio.wait_for(
                    self.ws.recv(),
                    timeout=keep_alive_interval
                )
                last_activity = time.time()
                start_time = time.time()
                
                # Log message size for debugging
                logger.debug(f"Received message of size {len(message)} bytes")
                
                # Process the received message
                data = json.loads(message)
                
                # Log minimal data details for debugging
                ask_count = len(data.get('asks', []))
                bid_count = len(data.get('bids', []))
                logger.debug(f"Parsed message: exchange={data.get('exchange')}, symbol={data.get('symbol')}, asks={ask_count}, bids={bid_count}")
                
                # Call the callback function with the received data
                await self.callback(data)
                
                # Calculate processing time
                processing_time = time.time() - start_time
                self.processing_times.append(processing_time)
                if len(self.processing_times) > 100:
                    self.processing_times.pop(0)
                
                self.last_receive_time = time.time()
                
            except asyncio.TimeoutError:
                # No data received for keep_alive_interval seconds
                inactive_time = time.time() - last_activity
                logger.warning(f"No data received for {inactive_time:.1f} seconds")
                
                # Check if we should attempt to reconnect
                if inactive_time > keep_alive_interval * 2:
                    logger.warning("Connection appears stalled, attempting reconnect")
                    await self.restart()
                    break
                
            except websockets.exceptions.ConnectionClosed:
                logger.warning("WebSocket connection closed")
                self.running = False
                break
            except json.JSONDecodeError as e:
                logger.error(f"Error parsing message: {e}")
                # Continue receiving - skip this message
            except Exception as e:
                logger.error(f"Error receiving data: {e}")
                await asyncio.sleep(1)  # Prevent tight loop on error

    def get_avg_processing_time(self) -> float:
        """Get the average processing time for ticks"""
        if not self.processing_times:
            return 0
        return sum(self.processing_times) / len(self.processing_times)

    async def disconnect(self):
        """Disconnect from the WebSocket server"""
        if self.ws:
            self.running = False
            await self.ws.close()
            logger.info("Disconnected from WebSocket server")

    def update_symbol(self, symbol: str, exchange: str = None):
        """Update the symbol and reconnect"""
        self.symbol = symbol
        if exchange:
            self.exchange = exchange
        self.ws_url = f"wss://ws.gomarket-cpp.goquant.io/ws/l2-orderbook/{self.exchange}/{self.symbol}"
        
    async def restart(self):
        """Restart the WebSocket connection"""
        await self.disconnect()
        await asyncio.sleep(1)
        await self.connect()
        asyncio.create_task(self.receive_data()) 