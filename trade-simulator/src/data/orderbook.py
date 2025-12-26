import time
from dataclasses import dataclass
from typing import Dict, List, Tuple
import numpy as np
from loguru import logger


@dataclass
class OrderbookLevel:
    price: float
    quantity: float


class Orderbook:
    def __init__(self, symbol: str, max_levels: int = 100):
        """
        Initialize an orderbook for a specific symbol
        
        Args:
            symbol: Trading pair symbol
            max_levels: Maximum number of price levels to track
        """
        self.symbol = symbol
        self.max_levels = max_levels
        self.asks: List[OrderbookLevel] = []
        self.bids: List[OrderbookLevel] = []
        self.timestamp: str = ""
        self.exchange: str = ""
        self.last_update_time = 0
        self.update_count = 0
    
    def update(self, data: Dict) -> bool:
        """
        Update the orderbook with new data
        
        Args:
            data: L2 orderbook data from WebSocket
            
        Returns:
            bool: True if update was successful
        """
        try:
            start_time = time.time()
            
            self.timestamp = data.get("timestamp", "")
            self.exchange = data.get("exchange", "")
            self.symbol = data.get("symbol", self.symbol)
            
            # Convert asks to objects and sort by price (ascending)
            asks_data = data.get("asks", [])
            self.asks = [
                OrderbookLevel(price=float(level[0]), quantity=float(level[1]))
                for level in asks_data
            ]
            self.asks.sort(key=lambda x: x.price)
            self.asks = self.asks[:self.max_levels]
            
            # Convert bids to objects and sort by price (descending)
            bids_data = data.get("bids", [])
            self.bids = [
                OrderbookLevel(price=float(level[0]), quantity=float(level[1]))
                for level in bids_data
            ]
            self.bids.sort(key=lambda x: x.price, reverse=True)
            self.bids = self.bids[:self.max_levels]
            
            self.last_update_time = time.time()
            self.update_count += 1
            
            update_duration = time.time() - start_time
            logger.debug(f"Orderbook update processed in {update_duration*1000:.2f}ms")
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating orderbook: {e}")
            return False
    
    def get_mid_price(self) -> float:
        """Get the mid price of the orderbook"""
        if not self.asks or not self.bids:
            return 0
        
        best_ask = self.asks[0].price
        best_bid = self.bids[0].price
        
        return (best_ask + best_bid) / 2
    
    def get_spread(self) -> float:
        """Get the spread of the orderbook"""
        if not self.asks or not self.bids:
            return 0
        
        best_ask = self.asks[0].price
        best_bid = self.bids[0].price
        
        return best_ask - best_bid
    
    def get_market_depth(self, usd_amount: float) -> Tuple[float, float]:
        """
        Calculate the average execution price for market buying or selling
        the specified USD amount
        
        Args:
            usd_amount: The amount in USD to buy or sell
            
        Returns:
            Tuple[float, float]: (avg_buy_price, avg_sell_price)
        """
        if not self.asks or not self.bids:
            return 0, 0
        
        # Calculate average buy price (using asks)
        remaining_amount = usd_amount
        total_cost = 0
        total_quantity = 0
        
        for level in self.asks:
            level_price = level.price
            level_quantity = level.quantity
            level_value = level_price * level_quantity
            
            if level_value >= remaining_amount:
                # We can complete the order with this level
                quantity_needed = remaining_amount / level_price
                total_quantity += quantity_needed
                total_cost += remaining_amount
                remaining_amount = 0
                break
            else:
                # Take the entire level and continue
                total_quantity += level_quantity
                total_cost += level_value
                remaining_amount -= level_value
        
        avg_buy_price = total_cost / total_quantity if total_quantity > 0 else 0
        
        # Calculate average sell price (using bids)
        remaining_amount = usd_amount
        total_cost = 0
        total_quantity = 0
        
        for level in self.bids:
            level_price = level.price
            level_quantity = level.quantity
            level_value = level_price * level_quantity
            
            if level_value >= remaining_amount:
                # We can complete the order with this level
                quantity_needed = remaining_amount / level_price
                total_quantity += quantity_needed
                total_cost += remaining_amount
                remaining_amount = 0
                break
            else:
                # Take the entire level and continue
                total_quantity += level_quantity
                total_cost += level_value
                remaining_amount -= level_value
        
        avg_sell_price = total_cost / total_quantity if total_quantity > 0 else 0
        
        return avg_buy_price, avg_sell_price
    
    def calculate_slippage(self, size_usd: float, is_buy: bool = True) -> float:
        """
        Calculate the expected slippage for an order of given size
        
        Args:
            size_usd: Order size in USD
            is_buy: True for buy orders, False for sell orders
            
        Returns:
            float: The expected slippage as a percentage
        """
        if size_usd <= 0:
            return 0
            
        mid_price = self.get_mid_price()
        if mid_price == 0:
            return 0
            
        buy_price, sell_price = self.get_market_depth(size_usd)
        
        if is_buy:
            # For buys, slippage is how much more you pay than mid price
            if buy_price == 0:
                return 0
            return (buy_price - mid_price) / mid_price * 100
        else:
            # For sells, slippage is how much less you get than mid price
            if sell_price == 0:
                return 0
            return (mid_price - sell_price) / mid_price * 100
    
    def calculate_volatility(self, window_size: int = 20) -> float:
        """
        Calculate a simple volatility estimate based on spread
        
        Args:
            window_size: Size of the window for calculation
            
        Returns:
            float: The estimated volatility
        """
        # In a real system, you'd use a time series of prices
        # For this simulation, we'll use a simple approach based on the spread
        mid_price = self.get_mid_price()
        spread = self.get_spread()
        
        if mid_price == 0:
            return 0
            
        # Simple volatility estimate as a percentage of mid price
        return spread / mid_price * 100
    
    def get_available_liquidity(self, levels: int = 10) -> Tuple[float, float]:
        """
        Calculate the total available liquidity in the orderbook
        
        Args:
            levels: Number of levels to consider
            
        Returns:
            Tuple[float, float]: (bid_liquidity, ask_liquidity) in USD
        """
        ask_liquidity = sum(level.price * level.quantity 
                          for level in self.asks[:levels])
        bid_liquidity = sum(level.price * level.quantity 
                          for level in self.bids[:levels])
        
        return bid_liquidity, ask_liquidity 