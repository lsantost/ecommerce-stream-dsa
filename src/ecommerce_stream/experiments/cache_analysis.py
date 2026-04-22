from __future__ import annotations

import random
from dataclasses import dataclass

from ecommerce_stream.data_structures.cuckoo_hash import CuckooHashTable
from ecommerce_stream.data_structures.lru_cache import LRUCache
from ecommerce_stream.domain.product import Product
from ecommerce_stream.indexes.product_catalog import ProductCatalog
from ecommerce_stream.services.search_service import SearchService


@dataclass(slots=True)
class CacheAnalysisResult:
    workload_size: int
    cache_capacity: int
    distinct_products: int
    total_queries: int
    hits: int
    misses: int
    hit_rate: float


def make_products(n: int) -> list[Product]:
    products: list[Product] = []
    for i in range(n):
        products.append(
            Product(
                product_id=f"p{i}",
                sku=f"SKU-{i:06d}",
                name=f"Product {i}",
                category=f"Category-{i % 10}",
                brand=f"Brand-{i % 5}",
                price=float((i % 1000) + 1),
            )
        )
    return products


def build_catalog(products: list[Product]) -> ProductCatalog:
    catalog = ProductCatalog(
        sku_index=CuckooHashTable(),
        name_index=CuckooHashTable(),
        category_index=CuckooHashTable(),
    )
    for product in products:
        catalog.add_product(product)
    return catalog


def make_query_workload(
    products: list[Product],
    workload_size: int,
    seed: int = 42,
) -> list[str]:
    """
    Build a skewed workload using a Zipf-like popularity distribution.
    More popular products are queried more often.
    """
    rng = random.Random(seed)
    skus = [product.sku for product in products]
    weights = [1 / (i + 1) for i in range(len(skus))]
    return rng.choices(skus, weights=weights, k=workload_size)


def run_cached_sku_workload(
    products: list[Product],
    workload_size: int,
    cache_capacity: int,
    seed: int = 42,
) -> CacheAnalysisResult:
    catalog = build_catalog(products)
    cache = LRUCache(capacity=cache_capacity)
    search_service = SearchService(catalog=catalog, cache=cache)

    query_skus = make_query_workload(
        products=products,
        workload_size=workload_size,
        seed=seed,
    )

    for sku in query_skus:
        _ = search_service.search_by_sku(sku)

    stats = search_service.cache_stats()
    assert stats is not None

    return CacheAnalysisResult(
        workload_size=workload_size,
        cache_capacity=cache_capacity,
        distinct_products=len(products),
        total_queries=workload_size,
        hits=int(stats["hits"]),
        misses=int(stats["misses"]),
        hit_rate=float(stats["hit_rate"]),
    )


def run_cache_analysis(
    distinct_products: int = 1000,
    workload_sizes: list[int] | None = None,
    cache_capacities: list[int] | None = None,
    seed: int = 42,
) -> list[CacheAnalysisResult]:
    if workload_sizes is None:
        workload_sizes = [1_000, 5_000, 10_000]

    if cache_capacities is None:
        cache_capacities = [50, 200]

    products = make_products(distinct_products)

    results: list[CacheAnalysisResult] = []

    for capacity in cache_capacities:
        for workload_size in workload_sizes:
            results.append(
                run_cached_sku_workload(
                    products=products,
                    workload_size=workload_size,
                    cache_capacity=capacity,
                    seed=seed,
                )
            )

    return results