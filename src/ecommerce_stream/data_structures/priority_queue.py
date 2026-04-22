import heapq
from typing import Any


class OrderPriorityQueue:
    """
    Heap-based priority queue for processing orders.

    Lower numeric priority = higher processing priority:
    express   -> 0
    standard  -> 1
    scheduled -> 2
    """

    def __init__(self) -> None:
        self._heap: list[tuple[int, int, int, Any]] = []
        self._seq = 0

    def push(self, priority: int, timestamp_ms: int, order: Any) -> None:
        """
        Insert an order into the queue.

        Tuple order:
        (priority, timestamp_ms, sequence_number, payload)
        """
        heapq.heappush(self._heap, (priority, timestamp_ms, self._seq, order))
        self._seq += 1

    def pop(self) -> Any | None:
        """Pop the next highest-priority order."""
        if not self._heap:
            return None
        return heapq.heappop(self._heap)[-1]

    def peek(self) -> Any | None:
        """Peek the next highest-priority order without removing it."""
        if not self._heap:
            return None
        return self._heap[0][-1]

    def is_empty(self) -> bool:
        return len(self._heap) == 0

    def __len__(self) -> int:
        return len(self._heap)