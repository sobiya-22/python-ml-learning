# Trade Simulator

A high-performance trade simulator leveraging real-time market data to estimate transaction costs and market impact.

## Features

- Real-time L2 orderbook data processing via WebSocket
- Estimation of slippage, fees, and market impact
- Advanced models including Almgren-Chriss for market impact
- Performance metrics and optimization
- PyQt6-based UI for parameter input and result visualization

## Setup

1. Install dependencies:
```
pip install -r requirements.txt
```

2. Run the application:
```
python main.py
```

## Requirements

- Python 3.8+
- A VPN to access OKX (for market data)

## Architecture

The simulator consists of several components:

### Data Module
- `websocket_client.py`: Connects to the WebSocket API and receives real-time orderbook data
- `orderbook.py`: Maintains the current state of the orderbook and provides utility functions

### Models Module
- `cost_models.py`: Contains implementations of cost models:
  - `SlippageModel`: Linear regression model for slippage estimation
  - `FeeModel`: Rule-based fee calculation
  - `AlmgrenChrissModel`: Implementation of the Almgren-Chriss market impact model
  - `MakerTakerModel`: Logistic regression model for maker/taker proportion
  - `TotalCostModel`: Aggregates all cost components

### UI Module
- `main_window.py`: PyQt6-based user interface with input parameters and results display

### Utils Module
- `logging_utils.py`: Configuration for the logging system
- `performance.py`: Tracks and reports performance metrics

### Main Components
- `simulator.py`: Coordinates all components and calculates results
- `main.py`: Application entry point

## Transaction Cost Components

The simulator calculates several components of transaction costs:

1. **Slippage**: The difference between the expected price and the actual execution price
2. **Fees**: Exchange fees based on fee tier and maker/taker ratio
3. **Market Impact**: Price movement caused by the execution of an order
4. **Net Cost**: Total transaction cost including all components

## Models Used

### Slippage Model
Uses linear regression to estimate slippage based on:
- Order size (as a percentage of available liquidity)
- Market volatility
- Current liquidity

### Almgren-Chriss Market Impact Model
A widely used model for estimating the price impact of trades:
- Calculates both temporary (immediate) and permanent impact
- Considers order size relative to market volume
- Incorporates market volatility

### Maker/Taker Model
Uses logistic regression to predict the proportion of an order that will be executed as maker vs. taker:
- Considers order size, volatility, and spread
- Returns a probability between 0 and 1

## Performance Optimization

The simulator includes several optimizations:
- Efficient orderbook data structures for fast updates
- Performance tracking and reporting
- Asynchronous WebSocket processing
- Real-time latency measurement 