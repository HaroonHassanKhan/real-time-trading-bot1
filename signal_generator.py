import ccxt

class RealOrderExecutor:
    """Connects to a broker API to execute real Buy/Sell orders."""
    def __init__(self, api_key, api_secret, testnet=True):
        # Authenticate with account (using Binance as default example)
        # testnet=True connects to a fake money paper-trading server
        self.exchange = ccxt.binance({
            'apiKey': api_key,
            'secret': api_secret,
            'enableRateLimit': True,
        })
        
        if testnet:
            self.exchange.set_sandbox_mode(True)
            print("[System] Connected in TESTNET mode. No real money will be used.")
            
        self.trade_size = 0.001 # Amount of asset to buy/sell

    def execute_signal(self, symbol, matches):
        """Generates a final signal based on the highest ranked match and executes."""
        if not matches:
            return None
        
        # Pop the best match (smallest distance) from the top of the Min-Heap
        best_match = matches[0] 
        distance, name, action = best_match
        
        print(f"\n---> [ALERT] SIGNAL: {action} | Matched '{name}' (Distance: {distance:.3f})")
        print(f"[Broker] Executing REAL trade: {action} on {symbol}")

        try:
            if action == "BUY":
                # Only execute if keys are provided (mocked for safety if empty)
                if self.exchange.apiKey and self.exchange.apiKey != "YOUR_API_KEY":
                    order = self.exchange.create_market_buy_order(symbol, self.trade_size)
                    print(f"[Broker] Buy Order Successful! ID: {order['id']}")
                else:
                    print("[Broker] SKIPPED: No valid API Key provided.")
                    
            elif action == "SELL":
                if self.exchange.apiKey and self.exchange.apiKey != "YOUR_API_KEY":
                    order = self.exchange.create_market_sell_order(symbol, self.trade_size)
                    print(f"[Broker] Sell Order Successful! ID: {order['id']}")
                else:
                    print("[Broker] SKIPPED: No valid API Key provided.")
                    
        except Exception as e:
            print(f"[Error] Trade execution failed: {e}")
