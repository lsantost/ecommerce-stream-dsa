from __future__ import annotations

from ecommerce_stream.domain.product import Product
from ecommerce_stream.indexes.product_catalog import ProductCatalog
from ecommerce_stream.data_structures.lru_cache import LRUCache
from ecommerce_stream.utils.normalization import normalize_category, normalize_name


class SearchService:
    """
    Search facade over ProductCatalog.

    Supports:
    - search by SKU
    - search by exact normalized product name
    - search by normalized category

    Optionally uses an LRU cache for repeated queries.
    """

    def __init__(
        self,
        catalog: ProductCatalog,
        cache: LRUCache[tuple[str, str], Product | list[Product] | None] | None = None,
    ) -> None:
        self.catalog = catalog
        self.cache = cache

    def search_by_sku(self, sku: str) -> Product | None:
        cache_key = ("sku", sku)

        if self.cache is not None:
            cached = self.cache.get(cache_key)
            if cached is not None:
                return cached if isinstance(cached, Product) else None

        result = self.catalog.get_by_sku(sku)

        if self.cache is not None and result is not None:
            self.cache.put(cache_key, result)

        return result

    def search_by_exact_name(self, name: str) -> list[Product]:
        normalized_name = normalize_name(name)
        cache_key = ("name", normalized_name)

        if self.cache is not None:
            cached = self.cache.get(cache_key)
            if cached is not None:
                return cached if isinstance(cached, list) else []

        result = self.catalog.get_by_exact_name(name)

        if self.cache is not None:
            self.cache.put(cache_key, result)

        return result

    def search_by_category(self, category: str) -> list[Product]:
        normalized_category = normalize_category(category)
        cache_key = ("category", normalized_category)

        if self.cache is not None:
            cached = self.cache.get(cache_key)
            if cached is not None:
                return cached if isinstance(cached, list) else []

        result = self.catalog.get_by_category(category)

        if self.cache is not None:
            self.cache.put(cache_key, result)

        return result

    def clear_cache(self) -> None:
        if self.cache is not None:
            self.cache.clear()

    def cache_stats(self) -> dict[str, float | int] | None:
        if self.cache is None:
            return None
        return self.cache.stats()