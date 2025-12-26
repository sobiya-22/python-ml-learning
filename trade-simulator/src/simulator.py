import asyncio
import time
from typing import Dict, Optional, Any
from loguru import logger
import random

from src.data.websocket_client import OrderbookWebSocketClient
from src.data.orderbook import Orderbook
from src.models.cost_models import TotalCostModel


class TradeSimulator:
    """Main simulator class that connects all components"""
    
    def __init__(self):
        # Default parameters
        self.exchange = "okx"
        self.symbol = "BTC-USDT-SWAP"
        self.order_size = 100.0
        self.is_buy = True
        self.fee_tier = "VIP0"
        self.volatility = 5.0
        self.daily_volume = 1000000.0
        
        # Initialize components
        self.orderbook = Orderbook(self.symbol)
        self.cost_model = TotalCostModel()
        
        # Create WebSocket client
        self.ws_client = OrderbookWebSocketClient(self.process_orderbook_update, self.symbol, self.exchange)
        
        # Status tracking
        self.connected = False
        self.last_results = {}
        self.connection_status = "Disconnected"
        self.orderbook_status = "No data"
        
        # Performance tracking
        self.start_time = time.time()
        self.update_count = 0
        
        # Initialize with some default data to ensure UI has values
        self._init_default_data()
        
    async def start(self):
        """
        Start the simulator and connect to WebSocket
        
        Returns:
            bool: True if connection was successful, False otherwise
        """
        logger.info("Starting trade simulator")
        
        # Connect to WebSocket
        if await self.ws_client.connect():
            self.connected = True
            self.connection_status = f"Connected to {self.exchange.upper()} {self.symbol}"
            
            # Start receiving data
            asyncio.create_task(self.ws_client.receive_data())
            
            logger.info(f"Connected to {self.exchange.upper()} {self.symbol}")
            return True
        else:
            self.connection_status = "Connection failed"
            logger.error("Failed to connect to WebSocket")
            return False
    
    async def stop(self):
        """Stop the simulator and disconnect from WebSocket"""
        logger.info("Stopping trade simulator")
        await self.ws_client.disconnect()
        self.connected = False
        self.connection_status = "Disconnected"
    
    async def process_orderbook_update(self, data: Dict):
        """Process an orderbook update from WebSocket"""
        start_time = time.time()
        
        # Add debug logging
        logger.debug(f"Received orderbook update: {len(data.get('asks', []))} asks, {len(data.get('bids', []))} bids")
        
        # Update orderbook
        if self.orderbook.update(data):
            self.update_count += 1
            
            # Calculate results
            self.calculate_results()
            
            # Update status
            mid_price = self.orderbook.get_mid_price()
            self.orderbook_status = (f"Last update: {self.orderbook.timestamp}, "
                                    f"Mid price: {mid_price:.2f}, "
                                    f"Updates: {self.update_count}")
        else:
            logger.warning("Failed to update orderbook with received data")
        
        # Calculate processing time
        processing_time = (time.time() - start_time) * 1000  # in ms
        self.last_results["latency_ms"] = processing_time
    
    def calculate_results(self):
        """Calculate simulation results based on current orderbook"""
        if not self.orderbook.asks or not self.orderbook.bids:
            logger.warning("Cannot calculate results: orderbook has no asks or bids")
            return
        
        # Get orderbook metrics
        mid_price = self.orderbook.get_mid_price()
        spread = self.orderbook.get_spread()
        spread_bps = (spread / mid_price) * 10000 if mid_price > 0 else 0
        
        # Get available liquidity
        if self.is_buy:
            available_liquidity = sum(level.price * level.quantity 
                                    for level in self.orderbook.asks[:10])
        else:
            available_liquidity = sum(level.price * level.quantity 
                                    for level in self.orderbook.bids[:10])
        
        # Log key metrics for debugging
        logger.debug(f"Orderbook metrics - Mid price: {mid_price}, Spread: {spread}, Liquidity: {available_liquidity}")
        
        # Get volatility (either from user input or calculated)
        volatility = self.volatility
        if volatility <= 0:
            volatility = self.orderbook.calculate_volatility()
        
        # Calculate costs
        costs = self.cost_model.calculate_total_cost(
            order_size_usd=self.order_size,
            volatility=volatility,
            available_liquidity=available_liquidity,
            market_volume_usd=self.daily_volume,
            mid_price=mid_price,
            fee_tier=self.fee_tier,
            is_buy=self.is_buy,
            spread_bps=spread_bps
        )
        
        # Add additional metrics
        costs["mid_price"] = mid_price
        costs["spread"] = spread
        costs["spread_bps"] = spread_bps
        costs["available_liquidity"] = available_liquidity
        costs["volatility"] = volatility
        
        # Update last results
        self.last_results.update(costs)
    
    def update_settings(self, **kwargs):
        """Update simulator settings"""
        restart_required = False
        
        # Update exchange and symbol if changed
        if "exchange" in kwargs and kwargs["exchange"] != self.exchange:
            self.exchange = kwargs["exchange"]
            restart_required = True
            
        if "symbol" in kwargs and kwargs["symbol"] != self.symbol:
            self.symbol = kwargs["symbol"]
            restart_required = True
            
        # Update other parameters
        if "order_size" in kwargs:
            self.order_size = kwargs["order_size"]
            
        if "is_buy" in kwargs:
            self.is_buy = kwargs["is_buy"]
            
        if "fee_tier" in kwargs:
            self.fee_tier = kwargs["fee_tier"]
            
        if "volatility" in kwargs:
            self.volatility = kwargs["volatility"]
            
        if "daily_volume" in kwargs:
            self.daily_volume = kwargs["daily_volume"]
        
        # Restart WebSocket if needed
        if restart_required and self.connected:
            logger.info(f"Restarting WebSocket connection for {self.exchange} {self.symbol}")
            self.ws_client.update_symbol(self.symbol, self.exchange)
            asyncio.create_task(self.ws_client.restart())
            self.connection_status = f"Reconnecting to {self.exchange.upper()} {self.symbol}"
    
    def get_latest_results(self) -> Dict:
        """Get the latest simulation results"""
        return self.last_results
    
    def get_orderbook_status(self) -> str:
        """Get the current orderbook status"""
        return self.orderbook_status
    
    def get_connection_status(self) -> str:
        """Get the current connection status"""
        return self.connection_status 
    
    def _init_default_data(self):
        """Initialize simulator with some default data for display"""
        logger.debug("Initializing default data for display")
        
        # Sample mid price for BTC-USDT
        mid_price = 50000.0
        
        # Create some initial results
        self.last_results = {
            "slippage_pct": 0.05,
            "slippage_usd": self.order_size * 0.0005,
            "maker_fee_usd": self.order_size * 0.0008 * 0.2,
            "taker_fee_usd": self.order_size * 0.001 * 0.8,
            "total_fee_usd": self.order_size * 0.00096,
            "temporary_impact_pct": 0.02,
            "permanent_impact_pct": 0.01,
            "total_impact_pct": 0.03,
            "impact_usd": self.order_size * 0.0003,
            "net_cost_usd": self.order_size * 0.00176,
            "net_cost_pct": 0.176,
            "maker_ratio": 0.2,
            "taker_ratio": 0.8,
            "mid_price": mid_price,
            "spread": 10.0,
            "spread_bps": 2.0,
            "available_liquidity": 5000000.0,
            "volatility": self.volatility,
            "latency_ms": 0.5
        }
        
        # Add some simulated orderbook data
        self._init_simulated_orderbook(mid_price)
    
    def _init_simulated_orderbook(self, mid_price: float):
        """
        Initialize orderbook with simulated data
        
        Args:
            mid_price: Reference mid price to use for orderbook initialization
        """
        from src.data.orderbook import OrderbookLevel
        
        # Create simulated bid and ask levels
        spread = 10.0
        ask_base = mid_price + spread / 2
        bid_base = mid_price - spread / 2
        
        # Generate 10 levels on each side
        asks = []
        bids = []
        
        for i in range(10):
            # Add increasing prices for asks with decreasing quantities
            ask_price = ask_base + i * 5
            ask_qty = 1.0 / (i + 1) * 10
            asks.append(OrderbookLevel(price=ask_price, quantity=ask_qty))
            
            # Add decreasing prices for bids with decreasing quantities
            bid_price = bid_base - i * 5
            bid_qty = 1.0 / (i + 1) * 10
            bids.append(OrderbookLevel(price=bid_price, quantity=bid_qty))
        
        # Set the orderbook data
        self.orderbook.asks = sorted(asks, key=lambda x: x.price)
        self.orderbook.bids = sorted(bids, key=lambda x: x.price, reverse=True)
        self.orderbook.timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self.orderbook.exchange = self.exchange
        self.orderbook.last_update_time = time.time()
        
        # Update orderbook status
        self.orderbook_status = (f"Simulated data: {self.orderbook.timestamp}, "
                               f"Mid price: {mid_price:.2f}")
        
        logger.debug(f"Initialized simulated orderbook with {len(asks)} asks and {len(bids)} bids") 