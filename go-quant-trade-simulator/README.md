# Cryptocurrency Trade Simulator

A high-performance trade simulator that leverages real-time market data to estimate transaction costs and market impact for cryptocurrency markets.

## Overview

This simulator connects to WebSocket endpoints that stream full L2 orderbook data for cryptocurrency exchanges, and provides real-time estimations of:

- Expected Slippage (using quantile regression modeling)
- Expected Fees (rule-based fee model)
- Expected Market Impact (using the Almgren-Chriss model)
- Net Cost (Slippage + Fees + Market Impact)
- Maker/Taker proportion (logistic regression)
- Internal Latency (measured as processing time per tick)

## Requirements

- Python 3.8+
- tkinter (Python GUI library)
- numpy
- pandas
- websockets
- scipy

## Installation

1. Clone this repository:
```
git clone <repository-url>
cd go-quant-trade-simulator
```

2. Install the required dependencies:
```
pip install numpy pandas websockets scipy
```

3. Make sure you have tkinter installed (it comes with most Python installations)

## Usage

Run the simulator:

```
python main.py
```

### UI Components

The simulator's UI consists of:

- **Left Panel**: Input parameters including exchange, symbol, order type, quantity, volatility, and fee tier
- **Right Panel**: Output parameters including slippage, fees, market impact, and net cost
- **Bottom Panel**: Log display for tracking events and connection status

### Configuration

- **Exchange**: Currently supports OKX
- **Symbol**: Multiple cryptocurrency pairs (BTC-USDT-SWAP, ETH-USDT-SWAP, etc.)
- **Order Type**: Market orders (limit orders coming soon)
- **Quantity**: Transaction size in USD equivalent
- **Volatility**: Market parameter (can be manually adjusted)
- **Fee Tier**: Based on exchange fee structures

## Technical Architecture

### Components

1. **OrderBookData**: Manages and processes order book data
2. **WebSocketClient**: Handles WebSocket connections to exchange APIs
3. **SlippageModel**: Implements regression models for slippage estimation
4. **MarketImpactModel**: Implements the Almgren-Chriss model and other impact models
5. **MakerTakerModel**: Predicts maker/taker proportions for orders
6. **FeeModel**: Calculates fees based on exchange rules
7. **PerformanceMetrics**: Tracks system performance and latency

### Performance Optimizations

The simulator includes several optimizations:

- **Memory Management**: Efficient data structures (deques with maxlen) to limit memory usage
- **Processing Efficiency**: Vectorized calculations using NumPy for fast processing
- **Thread Management**: Separate UI thread from data processing
- **Latency Tracking**: Continuous monitoring of processing latency

### Market Models

1. **Slippage Estimation**:
   - Linear model: Simulates order execution through the book
   - Quantile regression: Adds confidence intervals

2. **Market Impact**:
   - Almgren-Chriss model: Mathematical model for market impact
   - Power law model: Alternative impact estimation

3. **Maker/Taker Proportion**:
   - Logistic regression to predict execution types

## The Almgren-Chriss Model

The Almgren-Chriss model is used to estimate market impact, based on:

- Temporary impact: Immediate price movement during execution
- Permanent impact: Lasting price change after execution
- Impact decay: How quickly the market recovers

The model uses parameters:
- σ (sigma): Price volatility
- α (alpha): Temporary impact factor
- β (beta): Permanent impact factor
- γ (gamma): Market impact exponent (typically 0.5-0.6)
- η (eta): Market resilience

## Accessing OKX

Important: You will need to use a VPN to access OKX for this simulation. Since the market data used is public, there is no requirement to create an account.

## License

MIT

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request. 