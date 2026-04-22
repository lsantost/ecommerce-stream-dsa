from __future__ import annotations

from ecommerce_stream.data_structures.trie import WeightedTrie
from ecommerce_stream.domain.events import Event
from ecommerce_stream.domain.product import Product
from ecommerce_stream.indexes.product_catalog import ProductCatalog
from ecommerce_stream.utils.normalization import normalize_name, normalize_prefix


class AutocompleteService:
    """
    Service that manages product autocomplete using a WeightedTrie.

    Responsibilities:
    - register products into the trie
    - maintain product popularity scores
    - update scores based on stream events
    - return user-facing suggestions
    """

    def __init__(
        self,
        trie: WeightedTrie,
        catalog: ProductCatalog,
    ) -> None:
        self.trie = trie
        self.catalog = catalog
        self.product_scores: dict[str, int] = {}

    def register_product(self, product: Product, initial_score: int = 0) -> None:
        """
        Insert a product into the trie using its normalized name.
        """
        normalized_name = normalize_name(product.name)
        self.product_scores[product.product_id] = initial_score
        self.trie.insert(normalized_name, product.product_id, initial_score)

    def process_event(self, event: Event) -> None:
        """
        Update product score according to incoming event type.
        """
        if not event.product_id:
            return

        product = self.catalog.get_by_product_id(event.product_id)
        if product is None:
            return

        delta = self._score_delta(event.event_type)
        if delta == 0:
            return

        new_score = self.product_scores.get(product.product_id, 0) + delta
        self.product_scores[product.product_id] = new_score

        self.trie.update_score(
            text=normalize_name(product.name),
            product_id=product.product_id,
            new_score=new_score,
        )

    def suggest(self, prefix: str, limit: int = 5) -> list[dict[str, int | str]]:
        """
        Return ranked autocomplete suggestions as user-facing dictionaries.
        """
        normalized_prefix = normalize_prefix(prefix)
        ranked = self.trie.suggest(normalized_prefix, limit=limit)

        suggestions: list[dict[str, int | str]] = []
        for score, product_id in ranked:
            product = self.catalog.get_by_product_id(product_id)
            if product is None:
                continue

            suggestions.append(
                {
                    "product_id": product.product_id,
                    "name": product.name,
                    "score": score,
                    "category": product.category,
                }
            )

        return suggestions

    def get_score(self, product_id: str) -> int:
        return self.product_scores.get(product_id, 0)

    @staticmethod
    def _score_delta(event_type: str) -> int:
        """
        Weighted event contribution to autocomplete ranking.

        Purchases dominate as requested by the project.
        """
        if event_type == "purchase":
            return 100
        if event_type == "add_to_cart":
            return 10
        if event_type == "view":
            return 2
        if event_type == "return":
            return -30
        return 0