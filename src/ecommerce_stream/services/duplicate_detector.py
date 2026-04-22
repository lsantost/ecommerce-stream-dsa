from __future__ import annotations

from ecommerce_stream.data_structures.bloom_filter import BloomFilter


class DuplicateDetector:
    """
    Duplicate detector using:
    1. Bloom Filter for fast probabilistic membership pre-check
    2. Exact set for confirmation and safe behavior in the demo

    Why both?
    - Bloom Filter gives the advanced data structure and memory efficiency story
    - Exact set prevents false positives from affecting core system logic
    """

    def __init__(self, bloom_filter: BloomFilter) -> None:
        self.bloom_filter = bloom_filter
        self.confirmed_seen: set[str] = set()

    def is_probable_duplicate(self, event_id: str) -> bool:
        """
        Fast probabilistic duplicate check.
        """
        return self.bloom_filter.might_contain(event_id)

    def is_confirmed_duplicate(self, event_id: str) -> bool:
        """
        Exact duplicate check.
        """
        return event_id in self.confirmed_seen

    def register(self, event_id: str) -> bool:
        """
        Register an event_id and return whether it is a confirmed duplicate.

        Flow:
        - check Bloom Filter first
        - add to Bloom Filter
        - confirm against exact set
        - store in exact set

        Returns:
        - True if the event_id was already seen before
        - False otherwise
        """
        probable = self.bloom_filter.might_contain(event_id)
        self.bloom_filter.add(event_id)

        already_seen = event_id in self.confirmed_seen
        self.confirmed_seen.add(event_id)

        return probable and already_seen

    def register_batch(self, event_ids: list[str]) -> dict[str, bool]:
        """
        Register multiple event IDs and return duplicate status per ID.
        """
        return {event_id: self.register(event_id) for event_id in event_ids}

    def seen_count(self) -> int:
        return len(self.confirmed_seen)