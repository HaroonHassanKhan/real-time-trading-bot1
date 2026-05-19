import math

def normalize_array(arr):
    """Min-Max normalization to scale values between 0 and 1 to compare 'shapes'."""
    if not arr:
        return arr
    min_val = min(arr)
    max_val = max(arr)
    if max_val - min_val == 0:
        return [0.0] * len(arr)
    return [(x - min_val) / (max_val - min_val) for x in arr]

def euclidean_distance(arr1, arr2):
    """Calculates Euclidean distance between two arrays of the same length."""
    if len(arr1) != len(arr2):
        raise ValueError("Arrays must be of the same length")
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(arr1, arr2)))
