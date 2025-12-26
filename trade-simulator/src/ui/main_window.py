import sys
import time
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QComboBox, QDoubleSpinBox, QSpinBox, QFormLayout,
    QPushButton, QGroupBox, QTableWidget, QTableWidgetItem, QSplitter
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont
import asyncio

from loguru import logger


class MainWindow(QMainWindow):
    """Main application window for the trade simulator"""
    
    def __init__(self, simulator):
        super().__init__()
        
        self.simulator = simulator
        self.initUI()
        
        # Update timer
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.updateOutputs)
        self.update_timer.start(100)  # Update 10 times per second
        
        # Connection retry timer
        self.connection_retry_timer = QTimer()
        self.connection_retry_timer.timeout.connect(self.retryConnection)
        
        # Track if using simulated data
        self.using_simulated_data = not self.simulator.connected
        if self.using_simulated_data:
            self.connection_retry_timer.start(10000)  # Try to reconnect every 10 seconds
        
    def initUI(self):
        """Initialize the user interface"""
        self.setWindowTitle("Trade Simulator")
        self.setGeometry(100, 100, 1200, 800)
        
        # Create main widget and layout
        main_widget = QWidget()
        main_layout = QHBoxLayout(main_widget)
        
        # Create splitter for resizable panels
        splitter = QSplitter(Qt.Orientation.Horizontal)
        main_layout.addWidget(splitter)
        
        # Create left panel (inputs)
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(10, 10, 10, 10)
        
        # Add input form
        input_group = QGroupBox("Input Parameters")
        input_form = QFormLayout()
        
        # Exchange selection
        self.exchange_combo = QComboBox()
        self.exchange_combo.addItem("OKX")
        input_form.addRow("Exchange:", self.exchange_combo)
        
        # Symbol selection
        self.symbol_combo = QComboBox()
        self.symbol_combo.addItems(["BTC-USDT-SWAP", "ETH-USDT-SWAP", "BTC-USDT", "ETH-USDT"])
        input_form.addRow("Symbol:", self.symbol_combo)
        
        # Order type selection
        self.order_type_combo = QComboBox()
        self.order_type_combo.addItem("Market")
        input_form.addRow("Order Type:", self.order_type_combo)
        
        # Order size
        self.order_size_spin = QDoubleSpinBox()
        self.order_size_spin.setRange(10, 10000)
        self.order_size_spin.setValue(100)
        self.order_size_spin.setSuffix(" USD")
        input_form.addRow("Order Size:", self.order_size_spin)
        
        # Order side
        self.order_side_combo = QComboBox()
        self.order_side_combo.addItems(["Buy", "Sell"])
        input_form.addRow("Order Side:", self.order_side_combo)
        
        # Volatility
        self.volatility_spin = QDoubleSpinBox()
        self.volatility_spin.setRange(0.1, 100)
        self.volatility_spin.setValue(5.0)
        self.volatility_spin.setSuffix(" %")
        input_form.addRow("Volatility:", self.volatility_spin)
        
        # Fee tier
        self.fee_tier_combo = QComboBox()
        self.fee_tier_combo.addItems(["VIP0", "VIP1", "VIP2", "VIP3", "VIP4", "VIP5"])
        input_form.addRow("Fee Tier:", self.fee_tier_combo)
        
        # Daily volume
        self.daily_volume_spin = QDoubleSpinBox()
        self.daily_volume_spin.setRange(1000, 10000000000)
        self.daily_volume_spin.setValue(1000000)
        self.daily_volume_spin.setSuffix(" USD")
        input_form.addRow("Daily Volume:", self.daily_volume_spin)
        
        input_group.setLayout(input_form)
        left_layout.addWidget(input_group)
        
        # Add apply button
        self.apply_button = QPushButton("Apply")
        self.apply_button.clicked.connect(self.applySettings)
        left_layout.addWidget(self.apply_button)
        
        # Add connection status
        self.connection_label = QLabel("Status: Disconnected")
        left_layout.addWidget(self.connection_label)
        
        # Add spacer
        left_layout.addStretch()
        
        # Create right panel (outputs)
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(10, 10, 10, 10)
        
        # Output table (simulation results)
        output_group = QGroupBox("Simulation Results")
        output_layout = QVBoxLayout()
        
        self.result_table = QTableWidget(9, 2)
        self.result_table.setHorizontalHeaderLabels(["Parameter", "Value"])
        self.result_table.verticalHeader().setVisible(False)
        self.result_table.horizontalHeader().setStretchLastSection(True)
        
        # Initialize result table rows
        result_rows = [
            "Expected Slippage",
            "Expected Fees",
            "Expected Market Impact",
            "Net Cost",
            "Maker/Taker Proportion",
            "Processing Latency",
            "Available Liquidity",
            "Mid Price",
            "Spread"
        ]
        
        for i, row_name in enumerate(result_rows):
            item = QTableWidgetItem(row_name)
            self.result_table.setItem(i, 0, item)
            value_item = QTableWidgetItem("N/A")
            self.result_table.setItem(i, 1, value_item)
        
        output_layout.addWidget(self.result_table)
        output_group.setLayout(output_layout)
        right_layout.addWidget(output_group)
        
        # Orderbook status
        self.orderbook_status = QLabel("Orderbook Status: No data")
        right_layout.addWidget(self.orderbook_status)
        
        # Add panels to splitter
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([400, 800])
        
        self.setCentralWidget(main_widget)
        
    def applySettings(self):
        """Apply the current settings and update the simulation"""
        exchange = self.exchange_combo.currentText().lower()
        symbol = self.symbol_combo.currentText()
        
        # Get other parameters
        order_size = self.order_size_spin.value()
        is_buy = self.order_side_combo.currentText() == "Buy"
        volatility = self.volatility_spin.value()
        fee_tier = self.fee_tier_combo.currentText()
        daily_volume = self.daily_volume_spin.value()
        
        # Update simulator settings
        self.simulator.update_settings(
            exchange=exchange,
            symbol=symbol,
            order_size=order_size,
            is_buy=is_buy,
            volatility=volatility,
            fee_tier=fee_tier,
            daily_volume=daily_volume
        )
        
        # Update connection label
        self.connection_label.setText(f"Status: Connecting to {exchange.upper()} {symbol}...")
        
        # Start retry timer if not connected
        if not self.simulator.connected:
            self.connection_retry_timer.start(5000)  # Try to reconnect every 5 seconds
        
    def updateOutputs(self):
        """Update the output displays with latest data"""
        sim_results = self.simulator.get_latest_results()
        orderbook_status = self.simulator.get_orderbook_status()
        connection_status = self.simulator.get_connection_status()
        
        # Check if connection status changed
        if "Connected" in connection_status and self.using_simulated_data:
            self.using_simulated_data = False
            self.connection_retry_timer.stop()
            logger.info("Switched from simulated to real data")
        
        # Debug log the received results
        if sim_results:
            logger.debug(f"Received results for UI update: {list(sim_results.keys())}")
        else:
            logger.debug("No simulation results available for UI update")
        
        # Update connection label with data source indication
        status_text = f"Status: {connection_status}"
        if self.using_simulated_data:
            status_text += " (Using simulated data)"
        self.connection_label.setText(status_text)
        
        # Update orderbook status
        self.orderbook_status.setText(f"Orderbook Status: {orderbook_status}")
        
        # Update result table
        if sim_results:
            # Format and update each row
            self.result_table.setItem(0, 1, QTableWidgetItem(f"{sim_results.get('slippage_pct', 0):.4f}%"))
            self.result_table.setItem(1, 1, QTableWidgetItem(f"{sim_results.get('total_fee_usd', 0):.4f} USD"))
            self.result_table.setItem(2, 1, QTableWidgetItem(f"{sim_results.get('total_impact_pct', 0):.4f}%"))
            self.result_table.setItem(3, 1, QTableWidgetItem(f"{sim_results.get('net_cost_usd', 0):.4f} USD"))
            
            maker_ratio = sim_results.get('maker_ratio', 0)
            taker_ratio = sim_results.get('taker_ratio', 0)
            self.result_table.setItem(4, 1, QTableWidgetItem(f"{maker_ratio:.2f}/{taker_ratio:.2f}"))
            
            latency = sim_results.get('latency_ms', 0)
            self.result_table.setItem(5, 1, QTableWidgetItem(f"{latency:.2f} ms"))
            
            liquidity = sim_results.get('available_liquidity', 0)
            self.result_table.setItem(6, 1, QTableWidgetItem(f"{liquidity:,.2f} USD"))
            
            mid_price = sim_results.get('mid_price', 0)
            self.result_table.setItem(7, 1, QTableWidgetItem(f"{mid_price:,.2f} USD"))
            
            spread = sim_results.get('spread', 0)
            self.result_table.setItem(8, 1, QTableWidgetItem(f"{spread:.2f} USD"))
        
    def retryConnection(self):
        """Try to reconnect to the WebSocket server"""
        if self.simulator.connected:
            self.connection_retry_timer.stop()
            return
        
        logger.info("Attempting to reconnect WebSocket...")
        
        # Create a task to restart the simulator's WebSocket connection
        loop = asyncio.get_event_loop()
        loop.create_task(self.simulator.ws_client.restart()) 