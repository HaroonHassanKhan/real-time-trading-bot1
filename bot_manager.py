import asyncio
import time
import random
from data_loader import RealMarketLoader
from pattern_storage import PatternStorage
from pattern_matcher import PatternMatcher
from signal_generator import RealOrderExecutor
import database

class BotManager:
    def __init__(self):
        # Default Configurations
        self.config = {
            "symbols": ["BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "XRP/USDT"],
            "timeframe": "1m",
            "window_size": 5,
            "threshold": 0.8,
            "poll_seconds": 5,
            "api_key": "YOUR_API_KEY",
            "api_secret": "YOUR_API_SECRET",
            "testnet": True
        }
        
        self.is_running = False
        self.task = None
        
        # Runtime variables mapping symbol -> data
        self.sliding_windows = {}
        self.history = {}  # symbol -> list of price records
        self.signals = {}  # symbol -> list of signal records
        self.mock_mode = False
        
        self.last_prices = {
            "BTC/USDT": 60000.0,
            "ETH/USDT": 3000.0,
            "SOL/USDT": 150.0,
            "BNB/USDT": 550.0,
            "XRP/USDT": 0.50
        }
        
        self.init_symbol_states()

    def init_symbol_states(self):
        for sym in self.config["symbols"]:
            if sym not in self.sliding_windows:
                self.sliding_windows[sym] = []
            if sym not in self.history:
                self.history[sym] = []
            if sym not in self.signals:
                self.signals[sym] = []
            if sym not in self.last_prices:
                self.last_prices[sym] = 100.0

    def start(self):
        if self.is_running:
            return False
        
        self.is_running = True
        self.init_symbol_states()
        
        # Start background loop in asyncio
        self.task = asyncio.create_task(self._loop())
        print(f"[BotManager] Background bot loop started.")
        return True
        
    def stop(self):
        if not self.is_running:
            return False
            
        self.is_running = False
        if self.task:
            self.task.cancel()
            self.task = None
        print(f"[BotManager] Background bot loop stopped.")
        return True
        
    def update_config(self, new_config: dict):
        # Update existing parameters safely
        for key in self.config:
            if key in new_config:
                if key == "symbols":
                    self.config[key] = list(new_config[key])
                elif key in ["window_size", "poll_seconds"]:
                    self.config[key] = int(new_config[key])
                elif key == "threshold":
                    self.config[key] = float(new_config[key])
                elif key == "testnet":
                    self.config[key] = bool(new_config[key])
                else:
                    self.config[key] = str(new_config[key])
        
        # Reset and initialize states
        self.init_symbol_states()
        print(f"[BotManager] Configuration updated: {self.config}")
        
    async def _loop(self):
        try:
            # Instantiate components based on current config
            loader = RealMarketLoader(timeframe=self.config["timeframe"])
            executor = RealOrderExecutor(
                api_key=self.config["api_key"],
                api_secret=self.config["api_secret"],
                testnet=self.config["testnet"]
            )
            
            print(f"[BotManager] Init: Symbols={self.config['symbols']}, Window={self.config['window_size']}, Threshold={self.config['threshold']}")
            
            while self.is_running:
                # Scan all configured symbols continuously
                for symbol in self.config["symbols"]:
                    if not self.is_running:
                        break
                        
                    price = None
                    
                    # Try fetching live price
                    if not self.mock_mode:
                        try:
                            # fetch price asynchronously in a separate thread to prevent blocking
                            price = await asyncio.to_thread(loader.get_latest_close_price, symbol)
                            if price is None:
                                print(f"[BotManager] Failed to fetch live price for {symbol}. Falling back to MOCK random walk.")
                                self.mock_mode = True
                        except Exception as e:
                            print(f"[BotManager] Error fetching live price for {symbol}: {e}. Switching to MOCK mode.")
                            self.mock_mode = True
                    
                    # Fetch price if mock mode active
                    if self.mock_mode or price is None:
                        # Random walk generator
                        change = random.uniform(-0.0018, 0.0022) # Slight upward trend
                        self.last_prices[symbol] = self.last_prices[symbol] * (1 + change)
                        price = round(self.last_prices[symbol], 2)
                        status_mode = "MOCK"
                    else:
                        self.last_prices[symbol] = price
                        status_mode = "LIVE"
                        
                    # Append to history
                    timestamp = time.strftime('%H:%M:%S')
                    price_record = {"price": price, "timestamp": timestamp, "mode": status_mode}
                    
                    if symbol not in self.history:
                        self.history[symbol] = []
                    self.history[symbol].append(price_record)
                    
                    # Limit history in memory to prevent memory bloat
                    if len(self.history[symbol]) > 100:
                        self.history[symbol].pop(0)
                        
                    # Add to sliding window (FIFO queue)
                    if symbol not in self.sliding_windows:
                        self.sliding_windows[symbol] = []
                    self.sliding_windows[symbol].append(price)
                    if len(self.sliding_windows[symbol]) > self.config["window_size"]:
                        self.sliding_windows[symbol].pop(0)
                        
                    print(f"[Bot] Symbol={symbol} | Mode={status_mode} | Price=${price:,.2f} | Window size {len(self.sliding_windows[symbol])}/{self.config['window_size']}")
                    
                    # Check for pattern matches if window is fully loaded
                    action_executed = "NONE"
                    matched_pattern_name = None
                    
                    if len(self.sliding_windows[symbol]) == self.config["window_size"]:
                        # Create temporary storage with DB patterns
                        db_patterns = database.get_all_patterns()
                        storage = PatternStorage()
                        for pat in db_patterns:
                            storage.insert_pattern(pat["name"], pat["pattern_data"], pat["signal"])
                            
                        matcher = PatternMatcher(storage, threshold=self.config["threshold"])
                        
                        # Run matching in thread to prevent CPU blocking
                        matches = await asyncio.to_thread(matcher.find_best_matches, self.sliding_windows[symbol])
                        
                        if matches:
                            best = matches[0] # top match (min-heap pops lowest distance)
                            dist, matched_pattern_name, action_executed = best
                            
                            # Log execution
                            print(f"[Bot Alert] MATCH found for {symbol}! Pattern '{matched_pattern_name}' -> {action_executed} (dist: {dist:.4f})")
                            
                            # Execute broker trade (async)
                            await asyncio.to_thread(executor.execute_signal, symbol, matches)
                            
                            # Add to signals cache
                            signal_record = {
                                "timestamp": timestamp,
                                "price": price,
                                "pattern": matched_pattern_name,
                                "action": action_executed,
                                "distance": round(dist, 4)
                            }
                            if symbol not in self.signals:
                                self.signals[symbol] = []
                            self.signals[symbol].append(signal_record)
                            if len(self.signals[symbol]) > 50:
                                self.signals[symbol].pop(0)
                            
                            # DB Persistence
                            database.log_trade(symbol, price, matched_pattern_name, action_executed, status_mode)
                        else:
                            # Log non-matches to SQLite
                            database.log_trade(symbol, price, None, "NONE", status_mode)
                    else:
                        # Logging price when window is still filling
                        database.log_trade(symbol, price, None, "NONE", status_mode)
                        
                # Async delay (sleep poll_seconds between complete sweeps)
                await asyncio.sleep(self.config["poll_seconds"])
                
        except asyncio.CancelledError:
            print("[BotManager] Bot task canceled.")
        except Exception as e:
            print(f"[BotManager] Loop crashed: {e}")
            self.is_running = False
            self.task = None

# Global instance of BotManager
bot = BotManager()
