from __future__ import annotations

from collections import defaultdict


class MetricsService:
    """
    Small in-memory metrics collector for demo and testing.

    Tracks:
    - counters
    - timing samples in milliseconds
    """

    def __init__(self) -> None:
        self.counters: dict[str, int] = defaultdict(int)
        self.timings_ms: dict[str, list[float]] = defaultdict(list)

    def increment(self, key: str, amount: int = 1) -> None:
        self.counters[key] += amount

    def get_count(self, key: str) -> int:
        return self.counters.get(key, 0)

    def record_timing(self, key: str, elapsed_ms: float) -> None:
        self.timings_ms[key].append(elapsed_ms)

    def get_avg_timing(self, key: str) -> float:
        values = self.timings_ms.get(key, [])
        if not values:
            return 0.0
        return sum(values) / len(values)

    def snapshot(self) -> dict[str, dict[str, float | int]]:
        return {
            "counters": dict(self.counters),
            "avg_timings_ms": {
                key: self.get_avg_timing(key)
                for key in self.timings_ms
            },
        }