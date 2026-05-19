class PatternStorage:
    """Stores and manages known trading patterns using a Hash Map."""
    def __init__(self):
        # Hash map: Key = Pattern Name, Value = {'pattern': [list], 'signal': "BUY"/"SELL"}
        self.patterns = {}

    def insert_pattern(self, name, pattern_data, signal):
        """O(1) Insertion."""
        self.patterns[name] = {
            'pattern': pattern_data,
            'signal': signal
        }
        print(f"[Storage] Inserted pattern: '{name}' -> {signal}")

    def delete_pattern(self, name):
        """O(1) Deletion."""
        if name in self.patterns:
            del self.patterns[name]
            print(f"[Storage] Deleted pattern: '{name}'")
        else:
            print(f"[Storage] Pattern '{name}' not found.")

    def search_pattern(self, name):
        """O(1) Search."""
        return self.patterns.get(name, None)

    def traverse_patterns(self):
        """O(N) Traversal over all stored patterns."""
        return self.patterns.items()
