"""
Websocket Client Module - For handling market data connections
"""

import asyncio
import json
import logging
import time
from datetime import datetime
import websockets
from collections import deque

logger = logging.getLogger("WebsocketClient")
logging.basicConfig(level=logging.INFO)

class WebSocketClient:
    """WebSocket client for connecting to exchange market data feeds"""

    def __init__(self, url, on_message_callback, reconnect_interval=5):
        self.url = url
        self.on_message_callback = on_message_callback
        self.reconnect_interval = reconnect_interval
        self.ws = None
        self.running = False
        self.connected = False
        self.connection_attempts = 0
        self.max_reconnect_attempts = 10
        self.last_message_time = None
        self.message_latencies = deque(maxlen=100)

    async def connect(self):
        """Connect to the WebSocket"""
        while self.running and self.connection_attempts < self.max_reconnect_attempts:
            try:
                self.connection_attempts += 1
                logger.info(f"Connecting to {self.url} (attempt {self.connection_attempts})")

                async with websockets.connect(self.url) as websocket:
                    self.ws = websocket
                    self.connected = True
                    self.connection_attempts = 0
                    logger.info(f"Connected to {self.url}")

                    # ✅ Send subscription message
                    subscription_msg = {
                        "op": "subscribe",
                        "args": [
                            {
                                "channel": "books5",  # ✅ Correct channel
                                "instId": "BTC-USDT-SWAP"  # ✅ Correct instrument
                            }
                        ]
                    }

                    await websocket.send(json.dumps(subscription_msg))
                    logger.info("Subscription message sent")

                    # Process messages
                    while self.running:
                        try:
                            message = await asyncio.wait_for(websocket.recv(), timeout=30)

                            received_time = time.time()
                            if self.last_message_time:
                                latency = (received_time - self.last_message_time) * 1000  # ms
                                self.message_latencies.append(latency)
                            self.last_message_time = received_time

                            await self.process_message(message)

                        except asyncio.TimeoutError:
                            logger.warning("WebSocket timeout, checking connection...")
                            try:
                                pong = await asyncio.wait_for(websocket.ping(), timeout=5)
                                await pong
                                logger.info("Connection alive")
                            except Exception:
                                logger.error("Connection dead, reconnecting...")
                                break
                        except websockets.exceptions.ConnectionClosed:
                            logger.warning("WebSocket connection closed")
                            break
                        except Exception as e:
                            logger.error(f"Error processing message: {e}")

                    self.connected = False
                    logger.info("WebSocket disconnected")

            except Exception as e:
                logger.error(f"WebSocket connection error: {e}")
                self.connected = False

            if self.running:
                await asyncio.sleep(self.reconnect_interval)

        if self.connection_attempts >= self.max_reconnect_attempts:
            logger.error(f"Max reconnection attempts ({self.max_reconnect_attempts}) reached.")

        self.connected = False

    async def process_message(self, message):
        """Process WebSocket messages"""
        try:
            logger.debug("Raw message received: %s", message)
            data = json.loads(message)
            if self.on_message_callback:
                self.on_message_callback(data)
        except json.JSONDecodeError:
            logger.error(f"Invalid JSON received: {message}")
        except Exception as e:
            logger.error(f"Error processing message: {e}")

    async def start(self):
        """Start the WebSocket client"""
        self.running = True
        await self.connect()

    async def stop(self):
        """Stop the WebSocket client"""
        self.running = False
        if self.ws:
            await self.ws.close()
        self.connected = False

    def get_avg_latency(self):
        """Get average message latency in milliseconds"""
        if not self.message_latencies:
            return 0
        return sum(self.message_latencies) / len(self.message_latencies)

    def is_connected(self):
        """Check if WebSocket is connected"""
        return self.connected