#!/usr/bin/env python3
"""
Trade Simulator - Main Application
This application simulates trading on cryptocurrency exchanges, calculating expected
transaction costs and market impact based on real-time L2 orderbook data.
"""

import asyncio
import json
import logging
import time
import threading
from datetime import datetime
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import numpy as np
import pandas as pd
import websockets
from collections import deque

# Import our modules
from orderbook import OrderBookData
from market_models import SlippageModel, MarketImpactModel, MakerTakerModel, FeeModel, PerformanceMetrics
from websocket_client import WebSocketClient

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("trade_simulator.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("TradeSim")

# Constants
DEFAULT_EXCHANGE = "OKX"
DEFAULT_SYMBOL = "BTC-USDT-SWAP"
DEFAULT_QUANTITY = 100  # USD
DEFAULT_VOLATILITY = 0.02  # 2%
DEFAULT_FEE_TIER = "VIP0"  # Basic tier

# OKX Fee Tiers
OKX_FEES = {
    "VIP0": {"maker": 0.0008, "taker": 0.0010},
    "VIP1": {"maker": 0.0007, "taker": 0.0009},
    "VIP2": {"maker": 0.0006, "taker": 0.0008},
    "VIP3": {"maker": 0.0005, "taker": 0.0007},
    "VIP4": {"maker": 0.0003, "taker": 0.0005},
    "VIP5": {"maker": 0.0000, "taker": 0.0003},
}

# Available symbols
AVAILABLE_SYMBOLS = [
    "BTC-USDT-SWAP", 
    "ETH-USDT-SWAP", 
    "SOL-USDT-SWAP", 
    "XRP-USDT-SWAP", 
    "ADA-USDT-SWAP"
]

# Market parameters (for Almgren-Chriss model)
MARKET_PARAMS = {
    "BTC-USDT-SWAP": {
        "sigma": 0.02,  # Price volatility
        "alpha": 0.1,   # Temporary impact factor
        "beta": 0.3,    # Permanent impact factor
        "gamma": 0.5,   # Market impact exponent (typically 0.5-0.6)
        "eta": 0.01,    # Market resilience
    },
    "ETH-USDT-SWAP": {
        "sigma": 0.025, 
        "alpha": 0.12,
        "beta": 0.35,
        "gamma": 0.5,
        "eta": 0.015,
    },
    "SOL-USDT-SWAP": {
        "sigma": 0.03,
        "alpha": 0.15,
        "beta": 0.4,
        "gamma": 0.5,
        "eta": 0.02,
    },
    # Default parameters for other symbols
    "default": {
        "sigma": 0.02,
        "alpha": 0.1,
        "beta": 0.3,
        "gamma": 0.5,
        "eta": 0.01,
    }
}

# WebSocket URLs
WS_URLS = {
    "OKX": "wss://ws.gomarket-cpp.goquant.io/ws/l2-orderbook/okx/"
}

class AsyncioThread(threading.Thread):
    """Thread for running asyncio event loop"""
    
    def __init__(self):
        super().__init__(daemon=True)
        self.loop = asyncio.new_event_loop()
        self.running = True
        
    def run(self):
        """Run the asyncio event loop in this thread"""
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()
        
    def stop(self):
        """Stop the asyncio event loop"""
        self.running = False
        self.loop.call_soon_threadsafe(self.loop.stop)
        
    def create_task(self, coro):
        """Create a task in the asyncio loop"""
        return asyncio.run_coroutine_threadsafe(coro, self.loop)

class TradingSimulator:
    """Main trading simulator application"""
    
    def __init__(self):
        """Initialize the trading simulator"""
        # Start asyncio thread first
        self.asyncio_thread = AsyncioThread()
        self.asyncio_thread.start()
        
        self.root = tk.Tk()
        self.root.title("High-Performance Trade Simulator")
        self.root.geometry("1200x800")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        
        # Set up orderbook data instance
        self.orderbook = OrderBookData(max_history=100)
        
        # Performance metrics
        self.metrics = PerformanceMetrics()
        
        # WebSocket client
        self.ws_client = None
        self.ws_task = None
        self.is_connected = False
        
        # UI variables
        self.exchange_var = tk.StringVar(value=DEFAULT_EXCHANGE)
        self.symbol_var = tk.StringVar(value=DEFAULT_SYMBOL)
        self.order_type_var = tk.StringVar(value="market")
        self.side_var = tk.StringVar(value="buy")
        self.quantity_var = tk.StringVar(value=str(DEFAULT_QUANTITY))
        self.volatility_var = tk.StringVar(value=str(DEFAULT_VOLATILITY))
        self.fee_tier_var = tk.StringVar(value=DEFAULT_FEE_TIER)
        
        # Output variables
        self.slippage_var = tk.StringVar(value="0.00%")
        self.fees_var = tk.StringVar(value="$0.00")
        self.market_impact_var = tk.StringVar(value="0.00%")
        self.net_cost_var = tk.StringVar(value="$0.00")
        self.maker_taker_var = tk.StringVar(value="0% / 100%")
        self.latency_var = tk.StringVar(value="0.00 ms")
        self.mid_price_var = tk.StringVar(value="$0.00")
        self.spread_var = tk.StringVar(value="$0.00 (0.00 bps)")
        
        # Set up the UI
        self.setup_ui()
        
        # Set up update loop
        self.update_loop()

    def setup_ui(self):
        """Set up the user interface"""
        # Create main frames
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Split into left (input) and right (output) panels
        left_frame = ttk.LabelFrame(main_frame, text="Input Parameters", padding=10)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        right_frame = ttk.LabelFrame(main_frame, text="Output Parameters", padding=10)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        # Bottom frame for logs
        bottom_frame = ttk.LabelFrame(self.root, text="Logs", padding=10)
        bottom_frame.pack(side=tk.BOTTOM, fill=tk.X, expand=False, padx=10, pady=10)
        
        # ---------- Left Panel (Input Parameters) ----------
        
        # Exchange selection
        ttk.Label(left_frame, text="Exchange:").grid(row=0, column=0, sticky=tk.W, pady=5)
        exchange_combo = ttk.Combobox(left_frame, textvariable=self.exchange_var, 
                                       values=list(WS_URLS.keys()), state="readonly")
        exchange_combo.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=5)
        exchange_combo.bind("<<ComboboxSelected>>", self.on_exchange_change)
        
        # Symbol selection
        ttk.Label(left_frame, text="Symbol:").grid(row=1, column=0, sticky=tk.W, pady=5)
        symbol_combo = ttk.Combobox(left_frame, textvariable=self.symbol_var, 
                                    values=AVAILABLE_SYMBOLS, state="readonly")
        symbol_combo.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=5)
        symbol_combo.bind("<<ComboboxSelected>>", self.on_symbol_change)
        
        # Order type
        ttk.Label(left_frame, text="Order Type:").grid(row=2, column=0, sticky=tk.W, pady=5)
        order_type_frame = ttk.Frame(left_frame)
        order_type_frame.grid(row=2, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Radiobutton(order_type_frame, text="Market", variable=self.order_type_var, 
                         value="market").pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(order_type_frame, text="Limit", variable=self.order_type_var, 
                         value="limit", state="disabled").pack(side=tk.LEFT)
        
        # Side (buy/sell)
        ttk.Label(left_frame, text="Side:").grid(row=3, column=0, sticky=tk.W, pady=5)
        side_frame = ttk.Frame(left_frame)
        side_frame.grid(row=3, column=1, sticky=(tk.W, tk.E), pady=5)
        ttk.Radiobutton(side_frame, text="Buy", variable=self.side_var, 
                         value="buy").pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(side_frame, text="Sell", variable=self.side_var, 
                         value="sell").pack(side=tk.LEFT)
        
        # Quantity
        ttk.Label(left_frame, text="Quantity (USD):").grid(row=4, column=0, sticky=tk.W, pady=5)
        quantity_entry = ttk.Entry(left_frame, textvariable=self.quantity_var, width=15)
        quantity_entry.grid(row=4, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Volatility
        ttk.Label(left_frame, text="Volatility:").grid(row=5, column=0, sticky=tk.W, pady=5)
        volatility_entry = ttk.Entry(left_frame, textvariable=self.volatility_var, width=15)
        volatility_entry.grid(row=5, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Fee tier
        ttk.Label(left_frame, text="Fee Tier:").grid(row=6, column=0, sticky=tk.W, pady=5)
        fee_tier_combo = ttk.Combobox(left_frame, textvariable=self.fee_tier_var, 
                                       values=list(OKX_FEES.keys()), state="readonly")
        fee_tier_combo.grid(row=6, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Connect button
        self.connect_button = ttk.Button(left_frame, text="Connect", command=self.toggle_connection)
        self.connect_button.grid(row=7, column=0, columnspan=2, pady=15)
        
        # ---------- Right Panel (Output Parameters) ----------
        
        # Current mid price
        ttk.Label(right_frame, text="Current Mid Price:").grid(row=0, column=0, sticky=tk.W, pady=5)
        ttk.Label(right_frame, textvariable=self.mid_price_var, width=15, 
                  background="light gray", relief="sunken", padding=5).grid(
                      row=0, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Current spread
        ttk.Label(right_frame, text="Current Spread:").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Label(right_frame, textvariable=self.spread_var, width=15, 
                  background="light gray", relief="sunken", padding=5).grid(
                      row=1, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Expected Slippage
        ttk.Label(right_frame, text="Expected Slippage:").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Label(right_frame, textvariable=self.slippage_var, width=15, 
                  background="light gray", relief="sunken", padding=5).grid(
                      row=2, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Expected Fees
        ttk.Label(right_frame, text="Expected Fees:").grid(row=3, column=0, sticky=tk.W, pady=5)
        ttk.Label(right_frame, textvariable=self.fees_var, width=15, 
                  background="light gray", relief="sunken", padding=5).grid(
                      row=3, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Expected Market Impact
        ttk.Label(right_frame, text="Expected Market Impact:").grid(row=4, column=0, sticky=tk.W, pady=5)
        ttk.Label(right_frame, textvariable=self.market_impact_var, width=15, 
                  background="light gray", relief="sunken", padding=5).grid(
                      row=4, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Net Cost
        ttk.Label(right_frame, text="Net Cost:").grid(row=5, column=0, sticky=tk.W, pady=5)
        ttk.Label(right_frame, textvariable=self.net_cost_var, width=15, 
                  background="light gray", relief="sunken", padding=5).grid(
                      row=5, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Maker/Taker proportion
        ttk.Label(right_frame, text="Maker/Taker Proportion:").grid(row=6, column=0, sticky=tk.W, pady=5)
        ttk.Label(right_frame, textvariable=self.maker_taker_var, width=15, 
                  background="light gray", relief="sunken", padding=5).grid(
                      row=6, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # Internal Latency
        ttk.Label(right_frame, text="Internal Latency:").grid(row=7, column=0, sticky=tk.W, pady=5)
        ttk.Label(right_frame, textvariable=self.latency_var, width=15, 
                  background="light gray", relief="sunken", padding=5).grid(
                      row=7, column=1, sticky=(tk.W, tk.E), pady=5)
        
        # ---------- Bottom Panel (Logs) ----------
        self.log_text = scrolledtext.ScrolledText(bottom_frame, height=10, width=100, wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.config(state=tk.DISABLED)
        
        # Initial log message
        self.log("Trade Simulator started. Connect to begin streaming orderbook data.")
        
    def log(self, message):
        """Add a message to the log panel"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_message = f"[{timestamp}] {message}\n"
        
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, log_message)
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
        
        # Also log to the console
        logger.info(message)
        
    def on_exchange_change(self, event=None):
        """Handle exchange selection change"""
        self.log(f"Exchange changed to {self.exchange_var.get()}")
        if self.is_connected:
            self.toggle_connection()  # Disconnect when exchange changes
            
    def on_symbol_change(self, event=None):
        """Handle symbol selection change"""
        self.log(f"Symbol changed to {self.symbol_var.get()}")
        if self.is_connected:
            self.toggle_connection()  # Disconnect when symbol changes
            
    def toggle_connection(self):
        """Toggle WebSocket connection"""
        if not self.is_connected:
            # Start connection
            self.connect_button.config(text="Disconnect", state="disabled")
            self.log(f"Connecting to {self.exchange_var.get()} for {self.symbol_var.get()}...")
            
            # Start the WebSocket connection using the asyncio thread
            future = self.asyncio_thread.create_task(self.start_websocket())
            future.add_done_callback(self.handle_websocket_task)
        else:
            # Stop connection
            self.connect_button.config(text="Connect", state="disabled")
            self.log("Disconnecting...")
            
            # Stop the WebSocket connection using the asyncio thread
            if self.ws_client:
                self.asyncio_thread.create_task(self.ws_client.stop())
                self.ws_client = None
            
            self.is_connected = False
            self.connect_button.config(state="normal")
            
    def handle_websocket_task(self, future):
        """Handle the result of the websocket connection task"""
        try:
            future.result()  # Get the result to catch any exceptions
        except Exception as e:
            # Handle any exceptions that occurred in the task
            self.log(f"Error in WebSocket connection: {e}")
            self.is_connected = False
            self.connect_button.config(text="Connect", state="normal")
            
    async def start_websocket(self):
        """Start the WebSocket connection"""
        try:
            exchange = self.exchange_var.get()
            symbol = self.symbol_var.get()
            
            # Construct the WebSocket URL
            ws_url = f"{WS_URLS[exchange]}{symbol.lower()}"
            
            # Initialize WebSocket client
            self.ws_client = WebSocketClient(
                url=ws_url,
                on_message_callback=self.on_websocket_message,
                reconnect_interval=5
            )
            
            # Start the WebSocket client
            self.is_connected = True
            
            # Use the root's after method to update the UI from the main thread
            self.root.after(0, lambda: self.connect_button.config(state="normal"))
            self.root.after(0, lambda: self.log(f"Connected to {exchange} for {symbol}"))
            
            # Start the WebSocket client
            await self.ws_client.start()
            
        except Exception as e:
            # Schedule UI updates to run in the main thread
            self.root.after(0, lambda: self.log(f"Error connecting to WebSocket: {e}"))
            self.is_connected = False
            self.root.after(0, lambda: self.connect_button.config(text="Connect", state="normal"))
            raise  # Re-raise the exception to be caught by handle_websocket_task
            
    def on_websocket_message(self, data):
        """Process incoming WebSocket messages"""
        # Measure latency
        self.metrics.start_timer()
        
        try:
            # Update the orderbook
            self.orderbook.update(data)
            
            # Process data immediately for output parameters
            self.recalculate_outputs()
            
            # Log latency
            processing_time = self.metrics.stop_timer()
            self.metrics.add_processing_latency(processing_time)
            
            # Log occasional updates from the main thread
            if hasattr(self.orderbook, 'tick_count') and self.orderbook.tick_count % 10 == 0:
                self.root.after(0, lambda: self.log(f"Processed orderbook tick #{self.orderbook.tick_count}"))
        
        except Exception as e:
            # Log error from the main thread
            self.root.after(0, lambda: self.log(f"Error processing orderbook data: {e}"))
            
    def recalculate_outputs(self):
        """Recalculate all output parameters based on current orderbook"""
        if not self.orderbook.current_book:
            return
            
        try:
            # Get input values
            side = self.side_var.get()
            order_type = self.order_type_var.get()
            quantity_usd = float(self.quantity_var.get())
            exchange = self.exchange_var.get()
            symbol = self.symbol_var.get()
            fee_tier = self.fee_tier_var.get()
            
            # Get market parameters
            market_params = MARKET_PARAMS.get(symbol, MARKET_PARAMS["default"])
            
            # Calculate mid price and spread
            if len(self.orderbook.mid_price_history) > 0:
                mid_price = self.orderbook.mid_price_history[-1]
                
                # Update UI from the main thread
                self.root.after(0, lambda: self.mid_price_var.set(f"${mid_price:.2f}"))
                
                if len(self.orderbook.spread_history) > 0:
                    spread = self.orderbook.spread_history[-1]
                    spread_bps = (spread / mid_price) * 10000 if mid_price > 0 else 0
                    
                    # Update UI from the main thread
                    self.root.after(0, lambda: self.spread_var.set(f"${spread:.2f} ({spread_bps:.2f} bps)"))
            
            # Calculate expected slippage using quantile regression model
            slippage = SlippageModel.quantile_regression(self.orderbook, side, quantity_usd)
            slippage_pct = slippage * 100
            
            # Calculate market impact using Almgren-Chriss model
            market_impact = MarketImpactModel.almgren_chriss(
                self.orderbook, market_params, quantity_usd, side
            )
            market_impact_pct = market_impact * 100
            
            # Calculate maker/taker proportion
            maker_pct, taker_pct = MakerTakerModel.predict_proportion(
                self.orderbook, order_type, quantity_usd, side
            )
            
            # Calculate fees
            fees = FeeModel.calculate_fees(
                exchange, fee_tier, order_type, quantity_usd, maker_pct/100, taker_pct/100
            )
            
            # Calculate net cost
            slippage_cost = slippage * quantity_usd
            impact_cost = market_impact * quantity_usd
            net_cost = slippage_cost + fees + impact_cost
            
            # Update all UI variables from the main thread
            self.root.after(0, lambda: self.slippage_var.set(f"{slippage_pct:.4f}%"))
            self.root.after(0, lambda: self.market_impact_var.set(f"{market_impact_pct:.4f}%"))
            self.root.after(0, lambda: self.maker_taker_var.set(f"{maker_pct:.1f}% / {taker_pct:.1f}%"))
            self.root.after(0, lambda: self.fees_var.set(f"${fees:.4f}"))
            self.root.after(0, lambda: self.net_cost_var.set(f"${net_cost:.4f}"))
            
            # Update latency
            avg_latency = self.metrics.get_avg_processing_latency()
            self.root.after(0, lambda: self.latency_var.set(f"{avg_latency:.2f} ms"))
            
        except Exception as e:
            logger.error(f"Error recalculating outputs: {e}")
            
    def update_loop(self):
        """Periodically update the UI"""
        # Schedule the next update
        self.root.after(100, self.update_loop)
        
        # Update latency
        avg_latency = self.metrics.get_avg_processing_latency()
        self.latency_var.set(f"{avg_latency:.2f} ms")
        
        # If connected but not receiving data for a while, show warning
        if self.is_connected and self.orderbook.last_update_time:
            time_since_update = time.time() - self.orderbook.last_update_time
            if time_since_update > 5:  # If no update for 5 seconds
                self.log(f"Warning: No orderbook updates received for {time_since_update:.1f} seconds")

    def on_close(self):
        """Handle window close event"""
        if self.is_connected and self.ws_client:
            # Stop the WebSocket client in the asyncio thread
            future = self.asyncio_thread.create_task(self.ws_client.stop())
            # Wait briefly for the task to complete
            try:
                self.root.after(500)  # Wait a bit for the stop to process
            except:
                pass
        
        # Stop the asyncio thread
        if hasattr(self, 'asyncio_thread'):
            self.asyncio_thread.stop()
        
        self.root.destroy()
        
    def run(self):
        """Run the application"""
        self.root.mainloop()


if __name__ == "__main__":
    # Create and run the simulator
    simulator = TradingSimulator()
    
    try:
        simulator.run()
    except KeyboardInterrupt:
        pass
    finally:
        if hasattr(simulator, 'asyncio_thread'):
            simulator.asyncio_thread.stop() 