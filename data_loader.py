import ccxt

class RealMarketLoader:
    def __init__(self, symbol='BTC/USDT', timeframe='1m'):
        # Connect to Binance (can be swapped to other ccxt supported exchanges)
        self.exchange = ccxt.binance()
        self.symbol = symbol
        self.timeframe = timeframe

    def get_latest_close_price(self, symbol=None):
        """Fetches the most recent real-world price (the last closed candle)."""
        target_symbol = symbol or self.symbol
        try:
            # Fetch the latest 2 candles to ensure we get a fully closed one
            # OHLCV data: [Timestamp, Open, High, Low, Close, Volume]
            ohlcv = self.exchange.fetch_ohlcv(target_symbol, self.timeframe, limit=2)
            
            # The last closed candle is typically at index 0 when limit=2
            latest_close = ohlcv[0][4] 
            return latest_close
        except Exception as e:
            print(f"[Error] Failed to fetch data from exchange for {target_symbol}: {e}")
            return None
