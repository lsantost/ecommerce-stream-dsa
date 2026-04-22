from __future__ import annotations

from collections import defaultdict

from ecommerce_stream.data_structures.count_min_sketch import CountMinSketch
from ecommerce_stream.data_structures.min_heap_topn import TopNHeap
from ecommerce_stream.domain.events import Event
from ecommerce_stream.domain.product import Product


class TopNTrackerService:
    """
    Real-time Top-N tracker by category.

    Authoritative source:
    - exact sales counters

    Optional parallel approximation:
    - Count-Min Sketch
    """

    def __init__(self, n: int = 10, cms: CountMinSketch | None = None) -> None:
        self.n = n
        self.cms = cms

        self.sales_exact: dict[tuple[str, str], int] = defaultdict(int)
        self.heap_by_category: dict[str, TopNHeap] = {}
        self.product_category: dict[str, str] = {}

    def register_product(self, product: Product) -> None:
        self.product_category[product.product_id] = product.category
        if product.category not in self.heap_by_category:
            self.heap_by_category[product.category] = TopNHeap(self.n)

    def process_event(self, event: Event) -> None:
        """
        Only purchase events affect Top-N sales ranking.
        """
        if event.event_type != "purchase":
            return

        if not event.product_id:
            return

        category = event.category or self.product_category.get(event.product_id)
        if not category:
            return

        if category not in self.heap_by_category:
            self.heap_by_category[category] = TopNHeap(self.n)

        key = (category, event.product_id)
        self.sales_exact[key] += 1
        new_score = self.sales_exact[key]

        self.heap_by_category[category].upsert(event.product_id, new_score)

        if self.cms is not None:
            self.cms.update(f"{category}|{event.product_id}", 1)

    def get_topn(self, category: str) -> list[tuple[int, str]]:
        heap = self.heap_by_category.get(category)
        if heap is None:
            return []
        return heap.items_desc()

    def get_exact_count(self, category: str, product_id: str) -> int:
        return self.sales_exact.get((category, product_id), 0)

    def get_estimated_count(self, category: str, product_id: str) -> int | None:
        if self.cms is None:
            return None
        return self.cms.estimate(f"{category}|{product_id}")