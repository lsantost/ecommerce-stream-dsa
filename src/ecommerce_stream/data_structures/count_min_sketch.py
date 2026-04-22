from __future__ import annotations

from ecommerce_stream.utils.hashing import stable_hash


class CountMinSketch:
    """
    Count-Min Sketch for approximate frequency estimation in streams.

    Properties:
    - update: O(depth)
    - estimate: O(depth)
    - no underestimation in standard positive-update usage
    - bounded memory: depth * width counters
    """

    def __init__(self, width: int = 2000, depth: int = 5) -> None:
        if width <= 0:
            raise ValueError("width must be greater than 0")
        if depth <= 0:
            raise ValueError("depth must be greater than 0")

        self.width = width
        self.depth = depth
        self.table: list[list[int]] = [[0] * width for _ in range(depth)]
        self.total_count = 0

    def update(self, key: str, count: int = 1) -> None:
        """
        Add count to the estimated frequency of key.
        """
        if count < 0:
            raise ValueError("count must be non-negative")

        if count == 0:
            return

        for row in range(self.depth):
            idx = self._index(row, key)
            self.table[row][idx] += count

        self.total_count += count

    def estimate(self, key: str) -> int:
        """
        Return the Count-Min Sketch estimate for key.
        """
        estimates = []
        for row in range(self.depth):
            idx = self._index(row, key)
            estimates.append(self.table[row][idx])
        return min(estimates)

    def bulk_update(self, keys: list[str]) -> None:
        for key in keys:
            self.update(key, 1)

    def _index(self, row: int, key: str) -> int:
        return stable_hash(key, seed=row + 1000) % self.width

    def __repr__(self) -> str:
        return (
            f"CountMinSketch(width={self.width}, depth={self.depth}, "
            f"total_count={self.total_count})"
        )