import heapq
from utils import euclidean_distance, normalize_array

class PatternMatcher:
    def __init__(self, storage, threshold=0.5):
        self.storage = storage
        self.threshold = threshold

    def find_best_matches(self, current_window):
        """
        Compares the current window with all stored patterns.
        Uses a Min-Heap to rank the closest matches.
        Prints verbose distance info so you can see what's happening.
        """
        norm_window = normalize_array(current_window)
        matches = []  # Min-Heap

        print(f"   [Matcher] Normalized Window: {[round(v, 3) for v in norm_window]}")

        for name, data in self.storage.traverse_patterns():
            stored_pattern = data['pattern']

            # Ensure size matches
            if len(stored_pattern) != len(norm_window):
                continue

            norm_stored = normalize_array(stored_pattern)
            dist = euclidean_distance(norm_window, norm_stored)

            print(f"   [Matcher] vs '{name}': distance = {dist:.4f} (threshold = {self.threshold})", end="")

            # If the shape is close enough
            if dist < self.threshold:
                # Push to heap: tuple format (distance, pattern_name, signal)
                heapq.heappush(matches, (dist, name, data['signal']))
                print("  --> MATCH!")
            else:
                print("  --> too far")

        if not matches:
            print("   [Matcher] No pattern matched this window.")

        return matches
