import websocket

def on_open(ws):
    print("WebSocket connected")

def on_message(ws, message):
    print("Message received:", message)

def on_error(ws, error):
    print("WebSocket error:", error)

def on_close(ws, close_status_code, close_msg):
    print("WebSocket closed")

# Create a WebSocketApp instance
ws = websocket.WebSocketApp(
    "wss://ws.gomarket-cpp.goquant.io/ws/l2-orderbook/okx/BTC-USDT-SWAP",
    on_open=on_open,
    on_message=on_message,
    on_error=on_error,
    on_close=on_close
)

# Run the WebSocket in a thread (non-blocking)
ws.run_forever()
