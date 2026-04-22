from __future__ import annotations

import random
import statistics
import time
from dataclasses import dataclass

from ecommerce_stream.data_structures.cuckoo_hash import CuckooHashTable
from ecommerce_stream.domain.product import Product


@dataclass(slots=True)
class ComplexityLookupResult:
    structure_name: str
    dataset_size: int
    mean_ms: float
    std_ms: float
    repetitions: int
    lookups_per_rep: int


def make_products(n: int) -> list[Product]:
    products: list[Product] = []
    for i in range(n):
        products.append(
            Product(
                product_id=f"p{i}",
                sku=f"SKU-{i:08d}",
                name=f"Product {i}",
                category=f"Category-{i % 10}",
                brand=f"Brand-{i % 5}",
                price=float((i % 1000) + 1),
            )
        )
    return products


def build_cuckoo_index(products: list[Product]) -> CuckooHashTable[str, str]:
    table = CuckooHashTable[str, str]()
    for product in products:
        table.put(product.sku, product.product_id)
    return table


def build_dict_index(products: list[Product]) -> dict[str, str]:
    return {product.sku: product.product_id for product in products}


def linear_scan_lookup(products: list[Product], sku: str) -> str | None:
    for product in products:
        if product.sku == sku:
            return product.product_id
    return None


def benchmark_cuckoo_lookup(
    products: list[Product],
    lookup_keys: list[str],
    repetitions: int = 100,
) -> ComplexityLookupResult:
    index = build_cuckoo_index(products)
    timings = []

    for _ in range(repetitions):
        start = time.perf_counter()
        for key in lookup_keys:
            _ = index.get(key)
        elapsed_ms = (time.perf_counter() - start) * 1000
        timings.append(elapsed_ms)

    return ComplexityLookupResult(
        structure_name="cuckoo_hash",
        dataset_size=len(products),
        mean_ms=statistics.mean(timings),
        std_ms=statistics.pstdev(timings) if len(timings) > 1 else 0.0,
        repetitions=repetitions,
        lookups_per_rep=len(lookup_keys),
    )


def benchmark_dict_lookup(
    products: list[Product],
    lookup_keys: list[str],
    repetitions: int = 100,
) -> ComplexityLookupResult:
    index = build_dict_index(products)
    timings = []

    for _ in range(repetitions):
        start = time.perf_counter()
        for key in lookup_keys:
            _ = index.get(key)
        elapsed_ms = (time.perf_counter() - start) * 1000
        timings.append(elapsed_ms)

    return ComplexityLookupResult(
        structure_name="python_dict",
        dataset_size=len(products),
        mean_ms=statistics.mean(timings),
        std_ms=statistics.pstdev(timings) if len(timings) > 1 else 0.0,
        repetitions=repetitions,
        lookups_per_rep=len(lookup_keys),
    )


def benchmark_linear_scan_lookup(
    products: list[Product],
    lookup_keys: list[str],
    repetitions: int = 100,
) -> ComplexityLookupResult:
    timings = []

    for _ in range(repetitions):
        start = time.perf_counter()
        for key in lookup_keys:
            _ = linear_scan_lookup(products, key)
        elapsed_ms = (time.perf_counter() - start) * 1000
        timings.append(elapsed_ms)

    return ComplexityLookupResult(
        structure_name="linear_scan",
        dataset_size=len(products),
        mean_ms=statistics.mean(timings),
        std_ms=statistics.pstdev(timings) if len(timings) > 1 else 0.0,
        repetitions=repetitions,
        lookups_per_rep=len(lookup_keys),
    )


def run_lookup_complexity_analysis(
    sizes: list[int],
    lookups_per_rep: int = 1000,
    repetitions: int = 100,
    seed: int = 42,
) -> list[ComplexityLookupResult]:
    rng = random.Random(seed)
    results: list[ComplexityLookupResult] = []

    for size in sizes:
        products = make_products(size)
        available_keys = [product.sku for product in products]
        sampled_keys = rng.choices(available_keys, k=min(lookups_per_rep, len(available_keys)))

        results.append(benchmark_cuckoo_lookup(products, sampled_keys, repetitions))
        results.append(benchmark_dict_lookup(products, sampled_keys, repetitions))
        results.append(benchmark_linear_scan_lookup(products, sampled_keys, repetitions))

    return results


def build_theoretical_curve_from_anchor(
    sizes: list[int],
    anchor_n: int,
    anchor_ms: float,
    complexity: str,
) -> list[float]:
    """
    Build a theoretical reference curve anchored at one empirical point.

    complexity:
    - "O(1)"
    - "O(n)"
    """
    if not sizes:
        return []

    if anchor_n <= 0:
        raise ValueError("anchor_n must be positive")

    if complexity == "O(1)":
        return [anchor_ms for _ in sizes]

    if complexity == "O(n)":
        return [anchor_ms * (n / anchor_n) for n in sizes]

    raise ValueError(f"Unsupported complexity: {complexity}")