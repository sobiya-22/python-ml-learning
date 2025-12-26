# Required Libraries
import dash
from dash import dcc, html, Input, Output, State
import dash_bootstrap_components as dbc
import websocket
import threading
import json
import time
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, LogisticRegression

# Globals
tick_data_global = {}
processing_latency = []

# Almgren-Chriss model for market impact (simplified)
def almgren_chriss_impact(volume, volatility, spread, gamma=2.5e-6):
    print(f"Calculating market impact: volume={volume}, volatility={volatility}, spread={spread}")
    return gamma * volume * volatility + 0.5 * spread

# Regression model for slippage (dummy coefficients for example)
def predict_slippage(price, volume):
    print(f"Predicting slippage: price={price}, volume={volume}")
    return 0.0005 * price + 0.000001 * volume

# Regression model for maker/taker ratio (dummy logistic regression)
def predict_maker_taker_ratio(volume):
    print(f"Predicting maker/taker ratio: volume={volume}")
    prob = 1 / (1 + np.exp(-0.01 * (volume - 100)))
    return prob

# Process tick data and simulate trade
def process_tick_data(asset, qty_usd, fee_tier):
    global tick_data_global
    print(f"Processing tick data for asset: {asset}, qty: {qty_usd}, fee_tier: {fee_tier}")
    tick = tick_data_global.get(asset, {})
    if not tick:
        print("No tick data available")
        return {k: '--' for k in OUTPUT_FIELDS}

    try:
        bids = tick["bids"]
        asks = tick["asks"]
        price = (float(bids[0][0]) + float(asks[0][0])) / 2
        spread = float(asks[0][0]) - float(bids[0][0])
        volume = qty_usd / price

        print(f"Mid price: {price}, Spread: {spread}, Volume: {volume}")

        # Market parameters
        volatility = 0.015  # fixed example volatility
        fee_rate = 0.001 if fee_tier == "Standard" else 0.0005

        # Models
        slippage = predict_slippage(price, volume)
        fees = qty_usd * fee_rate
        impact = almgren_chriss_impact(volume, volatility, spread)
        maker_prob = predict_maker_taker_ratio(volume)

        net_cost = slippage + fees + impact

        print(f"Slippage: {slippage}, Fees: {fees}, Impact: {impact}, Net Cost: {net_cost}, Maker Ratio: {maker_prob}")

        return {
            "Slippage ($)": f"{slippage:.4f}",
            "Fees ($)": f"{fees:.4f}",
            "Market Impact ($)": f"{impact:.4f}",
            "Net Cost ($)": f"{net_cost:.4f}",
            "Maker Ratio": f"{maker_prob:.2f}",
            "Latency (ms)": f"{np.mean(processing_latency[-50:]):.2f}" if processing_latency else "--"
        }
    except Exception as e:
        print(f"Error processing tick data: {e}")
        return {k: f"Error: {str(e)}" for k in OUTPUT_FIELDS}

# WebSocket thread
def start_ws(asset):
    ws_url = f"wss://ws.gomarket-cpp.goquant.io/ws/l2-orderbook/okx/{asset.upper()}-SWAP"

    def on_message(ws, message):
        global tick_data_global
        start_time = time.time()
        data = json.loads(message)
        tick_data_global[asset] = data
        latency = (time.time() - start_time) * 1000
        processing_latency.append(latency)
        print(f"Received tick data for {asset}, latency: {latency:.2f} ms")

    def on_error(ws, error):
        print("WebSocket Error:", error)

    def on_close(ws):
        print("WebSocket closed for asset:", asset)

    print(f"Starting WebSocket connection for asset: {asset}")
    ws = websocket.WebSocketApp(ws_url, on_message=on_message, on_error=on_error, on_close=on_close)
    ws.run_forever()

# Start WebSocket threads for multiple assets
ASSETS = ["BTC-USDT", "ETH-USDT"]
for asset in ASSETS:
    print(f"Launching WebSocket thread for asset: {asset}")
    threading.Thread(target=start_ws, args=(asset,), daemon=True).start()

# Dash App
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
app.title = "Crypto Trade Simulator"

OUTPUT_FIELDS = ["Slippage ($)", "Fees ($)", "Market Impact ($)", "Net Cost ($)", "Maker Ratio", "Latency (ms)"]

app.layout = dbc.Container([
    html.H2("High-Performance Crypto Trade Simulator"),
    dbc.Row([
        dbc.Col([
            html.Label("Asset"),
            dcc.Dropdown(id='asset', options=[{'label': a, 'value': a} for a in ASSETS], value='BTC-USDT'),
            html.Br(),
            html.Label("Order Quantity (USD)"),
            dcc.Input(id='qty', type='number', value=100, step=10),
            html.Br(), html.Br(),
            html.Label("Fee Tier"),
            dcc.Dropdown(id='fee', options=[{'label': 'Standard', 'value': 'Standard'}, {'label': 'VIP', 'value': 'VIP'}], value='Standard'),
            html.Br(),
            dbc.Button("Simulate Trade", id='simulate-btn', color='primary')
        ], width=4),

        dbc.Col([
            html.H4("Output Metrics"),
            html.Div(id='output-display')
        ])
    ])
], fluid=True)

@app.callback(
    Output('output-display', 'children'),
    Input('simulate-btn', 'n_clicks'),
    State('asset', 'value'),
    State('qty', 'value'),
    State('fee', 'value')
)
def update_output(n, asset, qty, fee):
    if not n:
        print("No simulation yet triggered")
        return "Click 'Simulate Trade' to begin."

    print(f"Simulating trade with asset={asset}, qty={qty}, fee={fee}")
    results = process_tick_data(asset, qty, fee)
    return html.Ul([html.Li(f"{k}: {v}") for k, v in results.items()])

if __name__ == '__main__':
    print("Starting Dash server...")
    app.run_server(debug=True)
