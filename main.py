import time
from data_loader import RealMarketLoader
from pattern_storage import PatternStorage
from pattern_matcher import PatternMatcher
from signal_generator import RealOrderExecutor
import matplotlib.pyplot as plt

def main():
    print("=" * 55)
    print("   LIVE Pattern-Based Trading Signal System")
    print("=" * 55)

    # ─── Configuration ───────────────────────────────────
    SYMBOL       = 'BTC/USDT'
    TIMEFRAME    = '1m'              # 1-minute candles
    WINDOW_SIZE  = 5                 # Sliding window length
    THRESHOLD    = 0.8               # Looser threshold so real data can match
    MAX_ROUNDS   = 15                # Bot stops after this many rounds
    POLL_SECONDS = 10                # Seconds between each price fetch

    API_KEY      = "2kY2Ko1lZJxQRvU16yf3CcijrCfZBuqDzBWp3qSrBEZCqBUfQVz4CWGHWF91iaEw"
    API_SECRET   = "bOQ6N6zllNK2YP2AymfGH2Lx4WFnBOSprl2k4CNEqsK8Zr9U7fphJyO6nfZI8TPI"

    # Initialize Components
    storage  = PatternStorage()
    loader   = RealMarketLoader(symbol=SYMBOL, timeframe=TIMEFRAME)
    matcher  = PatternMatcher(storage, threshold=THRESHOLD)
    executor = RealOrderExecutor(api_key=API_KEY, api_secret=API_SECRET, testnet=True)

    #  2. Insert Known Patterns 
    # These are normalized "shapes". After min-max normalization every
    # pattern becomes a curve between 0 and 1, so the shapes below
    # represent common price movements.

    # V-shape dip & recovery  (BUY signal)
    storage.insert_pattern("V Recovery",    [1.0, 0.6, 0.0, 0.5, 1.0], "BUY")
    # Gentle dip & rally      (BUY signal)
    storage.insert_pattern("Bull Dip",      [0.8, 0.5, 0.3, 0.6, 1.0], "BUY")
    # Steady climb            (BUY signal)
    storage.insert_pattern("Steady Rise",   [0.0, 0.25, 0.5, 0.75, 1.0], "BUY")

    # Inverted-V peak & drop  (SELL signal)
    storage.insert_pattern("Bear Peak",     [0.0, 0.5, 1.0, 0.5, 0.0], "SELL")
    # Gradual decline         (SELL signal)
    storage.insert_pattern("Steady Fall",   [1.0, 0.75, 0.5, 0.25, 0.0], "SELL")
    # Peak then crash         (SELL signal)
    storage.insert_pattern("Cliff Drop",    [0.5, 0.8, 1.0, 0.3, 0.0], "SELL")

    #  3. Setup Sliding Window 
    sliding_window = []
    history        = []
    signals_log    = []   # Track signals for the chart

    print(f"\n[Config] Symbol: {SYMBOL} | Window: {WINDOW_SIZE} | "
          f"Threshold: {THRESHOLD} | Rounds: {MAX_ROUNDS}")
    print(f"[System] Fetching a new price every {POLL_SECONDS}s ...\n")

    #  4. Main Loop (runs for MAX_ROUNDS) 
    for step in range(1, MAX_ROUNDS + 1):
        price = loader.get_latest_close_price()

        if price is None:
            print(f"[Round {step:02d}] Failed to fetch price. Retrying...")
            time.sleep(POLL_SECONDS)
            continue

        history.append(price)

        # Sliding window FIFO logic
        sliding_window.append(price)
        if len(sliding_window) > WINDOW_SIZE:
            sliding_window.pop(0)

        print(f"[Round {step:02d}] {time.strftime('%H:%M:%S')} | "
              f"Price: ${price:,.2f} | "
              f"Window ({len(sliding_window)}/{WINDOW_SIZE}): "
              f"{[round(p, 2) for p in sliding_window]}")

        
        if len(sliding_window) == WINDOW_SIZE:
            matches = matcher.find_best_matches(sliding_window)

            if matches:
                executor.execute_signal(SYMBOL, matches)
                best = matches[0]
                signals_log.append((step, price, best[2]))  # (step, price, action)

        # Wait before next fetch (skip wait on the last round)
        if step < MAX_ROUNDS:
            time.sleep(POLL_SECONDS)

    #  5. Summary
    print("\n" + "=" * 55)
    print("   SESSION COMPLETE")
    print("=" * 55)
    print(f"Total prices fetched : {len(history)}")
    print(f"Signals generated    : {len(signals_log)}")
    for s in signals_log:
        print(f"   Round {s[0]:02d} | ${s[1]:,.2f} -> {s[2]}")

    # ─── 6. Visualization ────────────────────────────────
    if history:
        plt.figure(figsize=(12, 5))
        plt.plot(history, marker='o', linestyle='-', label='Price', color='#2196F3')

        # Mark BUY / SELL signals on the chart
        for s in signals_log:
            idx = s[0] - 1  # step is 1-indexed, list is 0-indexed
            color = 'green' if s[2] == 'BUY' else 'red'
            marker = '^' if s[2] == 'BUY' else 'v'
            plt.scatter(idx, s[1], color=color, marker=marker,
                        s=200, zorder=5, label=s[2])

        plt.title(f"Live Session — {SYMBOL}")
        plt.xlabel("Round")
        plt.ylabel("Price (USDT)")
        plt.grid(True, alpha=0.3)
        # Deduplicate legend labels
        handles, labels = plt.gca().get_legend_handles_labels()
        by_label = dict(zip(labels, handles))
        plt.legend(by_label.values(), by_label.keys())
        plt.tight_layout()
        chart_path = "live_session_chart.png"
        plt.savefig(chart_path)
        print(f"\n[System] Chart saved as '{chart_path}'")

if __name__ == "__main__":
    main()
