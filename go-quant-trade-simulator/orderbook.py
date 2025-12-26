"""
OrderBook Module - For processing and analyzing orderbook data
"""

import numpy as np
import pandas as pd
from collections import deque
import time
from datetime import datetime
import threading
import logging

logger = logging.getLogger("OrderBook")

class OrderBookData:
    """Class to handle and process orderbook data"""
    
    def __init__(self, max_history=100):
        """
        Initialize OrderBookData
        
        Parameters:
        - max_history: Maximum number of orderbook snapshots to store
        """
        self.current_book = None
        self.history = deque(maxlen=max_history)
        self.mid_price_history = deque(maxlen=max_history)
        self.spread_history = deque(maxlen=max_history)
        self.timestamp_history = deque(maxlen=max_history)
        self.lock = threading.Lock()
        self.last_update_time = None
        self.latencies = deque(maxlen=100)
        self.volume_history = deque(maxlen=max_history)
        self.tick_count = 0
    
    def update(self, data):
        """
        Update the orderbook with new data
        
        Parameters:
        - data: Orderbook data in the format described in the WebSocket API
        """
        start_time = time.time()
        
        with self.lock:
            self.current_book = data
            self.history.append(data)
            self.tick_count += 1
            
            # Extract bids and asks
            try:
                bids = np.array([[float(price), float(qty)] for price, qty in data["bids"]], dtype=float)
                asks = np.array([[float(price), float(qty)] for price, qty in data["asks"]], dtype=float)
                
                # Calculate mid price and spread
                if len(bids) > 0 and len(asks) > 0:
                    best_bid = bids[0][0]
                    best_ask = asks[0][0]
                    
                    mid_price = (best_bid + best_ask) / 2
                    spread = best_ask - best_bid
                    
                    self.mid_price_history.append(mid_price)
                    self.spread_history.append(spread)
                    
                    # Calculate total volume in the book
                    bid_volume = np.sum(bids[:, 1])
                    ask_volume = np.sum(asks[:, 1])
                    total_volume = bid_volume + ask_volume
                    self.volume_history.append(total_volume)
                    
                    # Parse timestamp
                    try:
                        timestamp = datetime.strptime(data["timestamp"], "%Y-%m-%dT%H:%M:%SZ")
                        self.timestamp_history.append(timestamp)
                    except (ValueError, KeyError):
                        # If timestamp is not available, use current time
                        self.timestamp_history.append(datetime.now())
            except (KeyError, IndexError, ValueError) as e:
                logger.error(f"Error processing orderbook: {e}")
            
            self.last_update_time = time.time()
            processing_time = (self.last_update_time - start_time) * 1000  # in ms
            self.latencies.append(processing_time)
    
    def get_orderbook_depth(self, side, usd_amount):
        """
        Calculate the depth needed to fill a given USD amount
        
        Parameters:
        - side: "buy" or "sell"
        - usd_amount: Order size in USD
        
        Returns:
        - depth: Number of price levels needed
        """
        if not self.current_book:
            return 0
        
        try:
            book_side = np.array([[float(price), float(qty)] for price, qty in 
                                self.current_book["bids" if side == "buy" else "asks"]], dtype=float)
            
            if len(book_side) == 0:
                return 0
            
            cumulative_value = 0
            for i, (price, qty) in enumerate(book_side):
                level_value = price * qty
                cumulative_value += level_value
                if cumulative_value >= usd_amount:
                    return i + 1
            
            return len(book_side)  # If the entire book is not enough
        except (KeyError, ValueError) as e:
            logger.error(f"Error calculating orderbook depth: {e}")
            return 0
    
    def get_orderbook_imbalance(self):
        """
        Calculate orderbook imbalance (bid volume / total volume)
        
        Returns:
        - imbalance: Value between 0 and 1, where 0.5 means balanced
        """
        if not self.current_book:
            return 0.5  # Default to balanced
        
        try:
            bids = np.array([[float(price), float(qty)] for price, qty in self.current_book["bids"]], dtype=float)
            asks = np.array([[float(price), float(qty)] for price, qty in self.current_book["asks"]], dtype=float)
            
            if len(bids) == 0 or len(asks) == 0:
                return 0.5
                
            # Calculate total volume in first 5 levels
            bid_volume = np.sum(bids[:min(5, len(bids)), 1])
            ask_volume = np.sum(asks[:min(5, len(asks)), 1])
            total_volume = bid_volume + ask_volume
            
            if total_volume == 0:
                return 0.5
                
            return bid_volume / total_volume
        except (KeyError, ValueError) as e:
            logger.error(f"Error calculating orderbook imbalance: {e}")
            return 0.5
    
    def calculate_volatility(self, window=20):
        """
        Calculate price volatility based on historical data
        
        Parameters:
        - window: Number of ticks to use for calculation
        
        Returns:
        - volatility: Price volatility as standard deviation of returns
        """
        if len(self.mid_price_history) < 2:
            return 0
            
        try:
            prices = list(self.mid_price_history)[-window:]
            if len(prices) < 2:
                return 0
                
            returns = np.diff(prices) / prices[:-1]
            return np.std(returns)
        except Exception as e:
            logger.error(f"Error calculating volatility: {e}")
            return 0
    
    def get_avg_latency(self):
        """
        Return average processing latency in milliseconds
        
        Returns:
        - latency: Average processing latency in ms
        """
        if not self.latencies:
            return 0
        return sum(self.latencies) / len(self.latencies)
    
    def get_spread_bps(self):
        """
        Get current spread in basis points
        
        Returns:
        - spread_bps: Spread in basis points (1bp = 0.01%)
        """
        if not self.current_book or len(self.mid_price_history) == 0:
            return 0
            
        try:
            mid_price = self.mid_price_history[-1]
            spread = self.spread_history[-1] if self.spread_history else 0
            
            if mid_price > 0:
                return (spread / mid_price) * 10000  # Convert to basis points
            return 0
        except (IndexError, ZeroDivisionError):
            return 0
    
    def to_dataframe(self, max_levels=10):
        """
        Convert current orderbook to a pandas DataFrame
        
        Parameters:
        - max_levels: Maximum number of price levels to include
        
        Returns:
        - df: Pandas DataFrame with orderbook data
        """
        if not self.current_book:
            return pd.DataFrame()
            
        try:
            # Create bid and ask DataFrames
            bids = self.current_book["bids"][:max_levels]
            asks = self.current_book["asks"][:max_levels]
            
            bid_df = pd.DataFrame(bids, columns=["price", "quantity"])
            bid_df["side"] = "bid"
            
            ask_df = pd.DataFrame(asks, columns=["price", "quantity"])
            ask_df["side"] = "ask"
            
            # Convert to numeric
            bid_df["price"] = pd.to_numeric(bid_df["price"])
            bid_df["quantity"] = pd.to_numeric(bid_df["quantity"])
            bid_df["value"] = bid_df["price"] * bid_df["quantity"]
            
            ask_df["price"] = pd.to_numeric(ask_df["price"])
            ask_df["quantity"] = pd.to_numeric(ask_df["quantity"])
            ask_df["value"] = ask_df["price"] * ask_df["quantity"]
            
            # Combine and sort
            df = pd.concat([bid_df, ask_df])
            df = df.sort_values("price", ascending=False)
            
            return df
        except Exception as e:
            logger.error(f"Error converting orderbook to DataFrame: {e}")
            return pd.DataFrame()
    
    def get_statistics(self):
        """
        Get summary statistics about the orderbook
        
        Returns:
        - stats: Dictionary of orderbook statistics
        """
        if not self.current_book:
            return {}
            
        try:
            stats = {
                "tick_count": self.tick_count,
                "mid_price": self.mid_price_history[-1] if self.mid_price_history else None,
                "spread_bps": self.get_spread_bps(),
                "bid_levels": len(self.current_book["bids"]),
                "ask_levels": len(self.current_book["asks"]),
                "imbalance": self.get_orderbook_imbalance(),
                "volatility": self.calculate_volatility(),
                "avg_latency_ms": self.get_avg_latency()
            }
            return stats
        except Exception as e:
            logger.error(f"Error calculating orderbook statistics: {e}")
            return {}