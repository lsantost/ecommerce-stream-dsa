from __future__ import annotations

import math

from ecommerce_stream.utils.hashing import stable_hash


class BloomFilter:
    """
    Bloom Filter for probabilistic membership checking.

    Properties:
    - no false negatives
    - possible false positives
    - memory efficient for large streams
    """

    def __init__(self, expected_items: int, false_positive_rate: float) -> None:
        if expected_items <= 0:
            raise ValueError("expected_items must be greater than 0")
        if not (0 < false_positive_rate < 1):
            raise ValueError("false_positive_rate must be between 0 and 1")

        self.expected_items = expected_items
        self.false_positive_rate = false_positive_rate

        self.num_bits = self._optimal_num_bits(expected_items, false_positive_rate)
        self.num_hashes = self._optimal_num_hashes(expected_items, self.num_bits)

        self._bits = bytearray((self.num_bits + 7) // 8)
        self.count = 0

    def add(self, item: str) -> None:
        for idx in self._indexes(item):
            self._set_bit(idx)
        self.count += 1

    def might_contain(self, item: str) -> bool:
        for idx in self._indexes(item):
            if not self._get_bit(idx):
                return False
        return True

    def __contains__(self, item: str) -> bool:
        return self.might_contain(item)

    def bit_array_size_bytes(self) -> int:
        return len(self._bits)

    def _indexes(self, item: str) -> list[int]:
        return [
            stable_hash(item, seed=i) % self.num_bits
            for i in range(self.num_hashes)
        ]

    def _set_bit(self, idx: int) -> None:
        byte_index = idx // 8
        bit_offset = idx % 8
        self._bits[byte_index] |= 1 << bit_offset

    def _get_bit(self, idx: int) -> bool:
        byte_index = idx // 8
        bit_offset = idx % 8
        return bool(self._bits[byte_index] & (1 << bit_offset))

    @staticmethod
    def _optimal_num_bits(n: int, p: float) -> int:
        """
        m = -(n * ln(p)) / (ln(2)^2)
        """
        m = -(n * math.log(p)) / (math.log(2) ** 2)
        return max(8, math.ceil(m))

    @staticmethod
    def _optimal_num_hashes(n: int, m: int) -> int:
        """
        k = (m / n) * ln(2)
        """
        k = (m / n) * math.log(2)
        return max(1, round(k))

    def __repr__(self) -> str:
        return (
            f"BloomFilter(expected_items={self.expected_items}, "
            f"false_positive_rate={self.false_positive_rate}, "
            f"num_bits={self.num_bits}, num_hashes={self.num_hashes})"
        )