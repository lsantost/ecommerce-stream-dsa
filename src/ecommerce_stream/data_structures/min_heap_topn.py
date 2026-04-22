from __future__ import annotations

import heapq


class TopNHeap:
    """
    Maintain a Top-N leaderboard using:
    - a min-heap of (score, product_id)
    - a score_map with the latest valid score per product

    We allow stale heap entries and clean them lazily.
    This keeps updates simple and efficient.
    """

    def __init__(self, n: int) -> None:
        if n <= 0:
            raise ValueError("n must be greater than 0")

        self.n = n
        self.heap: list[tuple[int, str]] = []
        self.score_map: dict[str, int] = {}

    def upsert(self, product_id: str, score: int) -> None:
        """
        Insert or update a product score.
        """
        self.score_map[product_id] = score
        heapq.heappush(self.heap, (score, product_id))
        self._trim()

    def items_desc(self) -> list[tuple[int, str]]:
        """
        Return valid Top-N items sorted descending by score.
        """
        self._cleanup_root()

        valid_items = [
            (score, product_id)
            for product_id, score in self.score_map.items()
        ]
        valid_items.sort(key=lambda x: (-x[0], x[1]))
        return valid_items[: self.n]

    def __len__(self) -> int:
        return len(self.score_map)

    def _trim(self) -> None:
        """
        Keep only the top N products in score_map.
        Since heap may contain stale entries, we first build the current top-N
        from score_map, then rebuild the heap from that subset.
        """
        if len(self.score_map) <= self.n:
            return

        top_items = sorted(
            self.score_map.items(),
            key=lambda x: (-x[1], x[0]),
        )[: self.n]

        self.score_map = {product_id: score for product_id, score in top_items}
        self.heap = [(score, product_id) for product_id, score in self.score_map.items()]
        heapq.heapify(self.heap)

    def _cleanup_root(self) -> None:
        """
        Remove stale heap entries from the top if needed.
        """
        while self.heap:
            score, product_id = self.heap[0]
            current_score = self.score_map.get(product_id)

            if current_score is None:
                heapq.heappop(self.heap)
                continue

            if current_score != score:
                heapq.heappop(self.heap)
                continue

            break