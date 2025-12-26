"""
Market Models Module - For market impact, slippage, and fee calculations
"""

import numpy as np
from scipy.stats import linregress
import logging
import time
logger = logging.getLogger("MarketModels")

class SlippageModel:
    """Model for estimating slippage based on orderbook data"""
    
    @staticmethod
    def linear_model(orderbook, side, quantity_usd):
        """
        Simple linear model for slippage estimation
        
        Parameters:
        - orderbook: OrderBookData instance
        - side: "buy" or "sell"
        - quantity_usd: Order size in USD
        
        Returns:
        - Estimated slippage as a percentage
        """
        if not orderbook.current_book:
            return 0
        
        book_side = np.array([[float(price), float(qty)] for price, qty in 
                             orderbook.current_book["bids" if side == "sell" else "asks"]], dtype=float)
        
        if len(book_side) == 0:
            return 0
        
        # Calculate mid price
        if len(orderbook.mid_price_history) > 0:
            mid_price = orderbook.mid_price_history[-1]
        else:
            bid_prices = np.array([[float(price), float(qty)] for price, qty in orderbook.current_book["bids"]], dtype=float)
            ask_prices = np.array([[float(price), float(qty)] for price, qty in orderbook.current_book["asks"]], dtype=float)
            
            if len(bid_prices) > 0 and len(ask_prices) > 0:
                mid_price = (bid_prices[0][0] + ask_prices[0][0]) / 2
            else:
                return 0
        
        # Execute the order through the book
        remaining = quantity_usd
        executed_value = 0
        executed_quantity = 0
        
        for price, qty in book_side:
            level_value = price * qty
            
            if remaining <= level_value:
                # Partial execution at this level
                execution_qty = remaining / price
                executed_value += remaining
                executed_quantity += execution_qty
                break
            else:
                # Full execution at this level
                executed_value += level_value
                executed_quantity += qty
                remaining -= level_value
                
                if remaining <= 0:
                    break
        
        if executed_quantity == 0:
            return 0
            
        avg_execution_price = executed_value / executed_quantity
        
        # Calculate slippage as percentage
        if side == "buy":
            slippage = (avg_execution_price - mid_price) / mid_price
        else:  # sell
            slippage = (mid_price - avg_execution_price) / mid_price
            
        return max(0, slippage)  # Slippage should be non-negative
    
    @staticmethod
    def quantile_regression(orderbook, side, quantity_usd, quantile=0.95):
        """
        Quantile regression model for slippage estimation with confidence intervals
        
        Parameters:
        - orderbook: OrderBookData instance
        - side: "buy" or "sell"
        - quantity_usd: Order size in USD
        - quantile: Confidence level (0.95 means 95% confidence)
        
        Returns:
        - Estimated slippage as a percentage with quantile adjustment
        """
        # First get the base slippage estimate
        base_slippage = SlippageModel.linear_model(orderbook, side, quantity_usd)
        
        # If we don't have enough historical data, return the base estimate
        if len(orderbook.mid_price_history) < 10:
            return base_slippage
        
        # Calculate historical slippage volatility
        slippage_history = []
        for i in range(min(10, len(orderbook.history))):
            if i > 0:  # Skip the current book which is already included in base_slippage
                # Use historical data to simulate past slippage
                hist_book = orderbook.history[-(i+1)]
                temp_book = orderbook.current_book
                orderbook.current_book = hist_book
                hist_slippage = SlippageModel.linear_model(orderbook, side, quantity_usd)
                slippage_history.append(hist_slippage)
                orderbook.current_book = temp_book
        
        if not slippage_history:
            return base_slippage
            
        # Calculate standard deviation of historical slippage
        slippage_std = np.std(slippage_history)
        
        # Apply quantile adjustment (normal distribution)
        from scipy import stats
        # Convert quantile to z-score
        z_score = stats.norm.ppf(quantile)
        
        # Calculate adjusted slippage
        adjusted_slippage = base_slippage + z_score * slippage_std
        
        return max(0, adjusted_slippage)


class MarketImpactModel:
    """Implementation of market impact models"""
    
    @staticmethod
    def almgren_chriss(orderbook, market_params, quantity_usd, side):
        """
        Calculate expected market impact using Almgren-Chriss model
        
        Parameters:
        - orderbook: OrderBookData instance with current market data
        - market_params: Dictionary of market parameters
        - quantity_usd: Order size in USD
        - side: "buy" or "sell"
        
        Returns:
        - market_impact: Expected price impact as a percentage
        """
        if not orderbook.current_book or len(orderbook.mid_price_history) < 2:
            return 0
            
        # Current mid price
        mid_price = orderbook.mid_price_history[-1]
        
        # Calculate volatility from recent price history
        volatility = orderbook.calculate_volatility()
        if volatility == 0:
            volatility = market_params["sigma"]  # Use default if not enough data
            
        # Calculate market depth (liquidity)
        depth = orderbook.get_orderbook_depth(side, quantity_usd)
        
        # Calculate market impact
        # Temporary impact component
        sigma = volatility
        quantity_native = quantity_usd / mid_price  # Convert USD to native asset quantity
        
        # Adjust impact direction based on side
        side_factor = 1 if side == "buy" else -1
        
        # Temporary impact using square-root formula from Almgren-Chriss
        # Impact = σ * α * sign(X) * |X/V|^γ
        # where X is order size, V is market volume, γ typically ~0.5-0.6
        
        # Estimate daily volume based on orderbook depth as a proxy
        estimated_volume = depth * quantity_native * 10  # Rough approximation
        
        # Calculate market impact
        if estimated_volume > 0:
            relative_size = quantity_native / estimated_volume
            temporary_impact = sigma * market_params["alpha"] * side_factor * abs(relative_size) ** market_params["gamma"]
            permanent_impact = market_params["beta"] * side_factor * abs(relative_size)
            
            # Total impact as a percentage of price
            total_impact = abs(temporary_impact + permanent_impact) * (1 - np.exp(-market_params["eta"] * 1))  # Decay over 1 time unit
            return total_impact
        
        return 0
        
    @staticmethod
    def power_law(orderbook, quantity_usd, side, power=0.5, impact_factor=0.1):
        """
        Simple power law model for market impact
        
        Parameters:
        - orderbook: OrderBookData instance
        - quantity_usd: Order size in USD
        - side: "buy" or "sell"
        - power: Power law exponent (typically 0.5)
        - impact_factor: Factor to scale the impact
        
        Returns:
        - market_impact: Expected price impact as a percentage
        """
        if not orderbook.current_book or len(orderbook.mid_price_history) < 2:
            return 0
        
        # Current mid price
        mid_price = orderbook.mid_price_history[-1]
        
        # Calculate total orderbook depth
        book_side = np.array([[float(price), float(qty)] for price, qty in 
                             orderbook.current_book["bids" if side == "sell" else "asks"]], dtype=float)
        
        if len(book_side) == 0:
            return 0
            
        # Calculate total volume in the book
        total_volume = np.sum(book_side[:, 1])
        
        # Convert USD to asset quantity
        quantity_native = quantity_usd / mid_price
        
        # Calculate relative order size
        relative_size = quantity_native / total_volume if total_volume > 0 else 0
        
        # Apply power law model
        # I = k * (Q/V)^p where Q is order quantity, V is market volume, p is power
        impact = impact_factor * (relative_size ** power)
        
        return impact


class MakerTakerModel:
    """Model for estimating maker/taker proportion in executed orders"""
    
    @staticmethod
    def predict_proportion(orderbook, order_type, quantity_usd, side):
        """
        Predict the maker/taker proportion for an order
        
        Parameters:
        - orderbook: OrderBookData instance
        - order_type: Order type ("market", "limit")
        - quantity_usd: Order size in USD
        - side: "buy" or "sell"
        
        Returns:
        - (maker_pct, taker_pct): Proportion of maker and taker execution
        """
        # For market orders, it's always 0% maker, 100% taker
        if order_type == "market":
            return 0.0, 1.0
            
        # For limit orders, use logistic regression to estimate
        # taking into account:
        # 1. Distance from mid price
        # 2. Order book depth
        # 3. Recent price volatility
        
        # Simple heuristic for now: closer to mid = more maker
        # In a real implementation, we would build a proper logistic regression model
        
        # For demonstration, assume 70% maker, 30% taker for limit orders
        # This is a simplification; in reality, a more sophisticated model would be used
        return 0.7, 0.3


class FeeModel:
    """Model for calculating trading fees"""
    
    @staticmethod
    def calculate_fees(exchange, fee_tier, order_type, quantity_usd, maker_pct, taker_pct):
        """
        Calculate trading fees based on exchange fee tier
        
        Parameters:
        - exchange: Exchange name
        - fee_tier: Fee tier name
        - order_type: Order type
        - quantity_usd: Order size in USD
        - maker_pct: Percentage of order executed as maker
        - taker_pct: Percentage of order executed as taker
        
        Returns:
        - fee_amount: Fee amount in USD
        - fee_rate: Effective fee rate
        """
        # OKX fee structure as of May 2025
        OKX_FEES = {
            "VIP0": {"maker": 0.0008, "taker": 0.0010},
            "VIP1": {"maker": 0.0007, "taker": 0.0009},
            "VIP2": {"maker": 0.0006, "taker": 0.0008},
            "VIP3": {"maker": 0.0005, "taker": 0.0007},
            "VIP4": {"maker": 0.0003, "taker": 0.0005},
            "VIP5": {"maker": 0.0000, "taker": 0.0003},
        }
        
        # Get fee rates
        if exchange == "OKX":
            if fee_tier not in OKX_FEES:
                fee_tier = "VIP0"  # Default to base tier
                
            maker_fee = OKX_FEES[fee_tier]["maker"]
            taker_fee = OKX_FEES[fee_tier]["taker"]
        else:
            # Default fees for unknown exchanges
            maker_fee = 0.001  # 0.1%
            taker_fee = 0.002  # 0.2%
            
        # Calculate weighted fee
        effective_fee_rate = (maker_fee * maker_pct) + (taker_fee * taker_pct)
        fee_amount = quantity_usd * effective_fee_rate
        
        return fee_amount, effective_fee_rate


class PerformanceMetrics:
    """Class for measuring and tracking performance metrics"""
    
    def __init__(self):
        self.processing_latencies = []
        self.ui_update_latencies = []
        self.websocket_latencies = []
        self.start_time = None
        self.end_time = None
        
    def start_timer(self):
        """Start a performance timer"""
        self.start_time = time.time()
        
    def stop_timer(self):
        """Stop the performance timer and return elapsed time in milliseconds"""
        if self.start_time is None:
            return 0
            
        self.end_time = time.time()
        elapsed_ms = (self.end_time - self.start_time) * 1000
        return elapsed_ms
        
    def add_processing_latency(self, latency_ms):
        """Add a processing latency measurement"""
        self.processing_latencies.append(latency_ms)
        
    def add_ui_update_latency(self, latency_ms):
        """Add a UI update latency measurement"""
        self.ui_update_latencies.append(latency_ms)
        
    def add_websocket_latency(self, latency_ms):
        """Add a websocket latency measurement"""
        self.websocket_latencies.append(latency_ms)
        
    def get_avg_processing_latency(self):
        """Get average processing latency"""
        if not self.processing_latencies:
            return 0
        return sum(self.processing_latencies) / len(self.processing_latencies)
        
    def get_avg_ui_update_latency(self):
        """Get average UI update latency"""
        if not self.ui_update_latencies:
            return 0
        return sum(self.ui_update_latencies) / len(self.ui_update_latencies)
        
    def get_avg_websocket_latency(self):
        """Get average websocket latency"""
        if not self.websocket_latencies:
            return 0
        return sum(self.websocket_latencies) / len(self.websocket_latencies)
        
    def get_percentile_latency(self, percentile=95):
        """Get a percentile of processing latency"""
        if not self.processing_latencies:
            return 0
        return np.percentile(self.processing_latencies, percentile)
        
    def get_summary(self):
        """Get a performance summary"""
        return {
            "avg_processing_latency": self.get_avg_processing_latency(),
            "avg_ui_update_latency": self.get_avg_ui_update_latency(),
            "avg_websocket_latency": self.get_avg_websocket_latency(),
            "p95_processing_latency": self.get_percentile_latency(95),
            "total_measurements": len(self.processing_latencies)
        }

