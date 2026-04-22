from __future__ import annotations

import random
import statistics
import time
from dataclasses import dataclass

from ecommerce_stream.data_structures.trie import WeightedTrie
from ecommerce_stream.domain.product import Product
from ecommerce_stream.utils.normalization import normalize_name, normalize_prefix


@dataclass(slots=True)
class ComplexityTrieResult:
    structure_name: str
    dataset_size: int
    mean_ms: float
    std_ms: float
    repetitions: int
    queries_per_rep: int


def make_products(n: int) -> list[Product]:
    """
    Build synthetic products with repeated prefix families so autocomplete
    has meaningful prefix matches.
    """
    families = [
        ("iphone", "Electronics", "Apple"),
        ("galaxy", "Electronics", "Samsung"),
        ("charger", "Electronics", "Anker"),
        ("chair", "Furniture", "ErgoHome"),
        ("desk", "Furniture", "WorkPro"),
        ("monitor", "Electronics", "LG"),
    ]

    products: list[Product] = []
    for i in range(n):
        family_name, category, brand = families[i % len(families)]
        name = f"{family_name} model {i}"
        products.append(
            Product(
                product_id=f"p{i}",
                sku=f"SKU-{i:08d}",
                name=name,
                category=category,
                brand=brand,
                price=float((i % 1000) + 1),
            )
        )
    return products


def build_trie(products: list[Product], k: int = 5) -> WeightedTrie:
    trie = WeightedTrie(k=k)
    for i, product in enumerate(products):
        trie.insert(normalize_name(product.name), product.product_id, score=i + 1)
    return trie


def naive_prefix_search(
    products: list[Product],
    prefix: str,
    limit: int = 5,
) -> list[tuple[int, str]]:
    normalized_prefix = normalize_prefix(prefix)
    matches: list[tuple[int, str]] = []

    for i, product in enumerate(products):
        normalized_name = normalize_name(product.name)
        if normalized_name.startswith(normalized_prefix):
            score = i + 1
            matches.append((score, product.product_id))

    matches.sort(key=lambda x: (-x[0], x[1]))
    return matches[:limit]


def benchmark_trie_suggest(
    products: list[Product],
    prefixes: list[str],
    repetitions: int = 100,
    top_k: int = 5,
) -> ComplexityTrieResult:
    trie = build_trie(products, k=top_k)
    timings = []

    for _ in range(repetitions):
        start = time.perf_counter()
        for prefix in prefixes:
            _ = trie.suggest(normalize_prefix(prefix), limit=top_k)
        elapsed_ms = (time.perf_counter() - start) * 1000
        timings.append(elapsed_ms)

    return ComplexityTrieResult(
        structure_name="trie",
        dataset_size=len(products),
        mean_ms=statistics.mean(timings),
        std_ms=statistics.pstdev(timings) if len(timings) > 1 else 0.0,
        repetitions=repetitions,
        queries_per_rep=len(prefixes),
    )


def benchmark_naive_prefix_scan(
    products: list[Product],
    prefixes: list[str],
    repetitions: int = 100,
    top_k: int = 5,
) -> ComplexityTrieResult:
    timings = []

    for _ in range(repetitions):
        start = time.perf_counter()
        for prefix in prefixes:
            _ = naive_prefix_search(products, prefix, limit=top_k)
        elapsed_ms = (time.perf_counter() - start) * 1000
        timings.append(elapsed_ms)

    return ComplexityTrieResult(
        structure_name="naive_prefix_scan",
        dataset_size=len(products),
        mean_ms=statistics.mean(timings),
        std_ms=statistics.pstdev(timings) if len(timings) > 1 else 0.0,
        repetitions=repetitions,
        queries_per_rep=len(prefixes),
    )


def run_trie_complexity_analysis(
    sizes: list[int],
    queries_per_rep: int = 200,
    repetitions: int = 100,
    seed: int = 42,
) -> list[ComplexityTrieResult]:
    rng = random.Random(seed)
    results: list[ComplexityTrieResult] = []

    candidate_prefixes = [
        "iph",
        "iphone",
        "gal",
        "cha",
        "char",
        "desk",
        "mon",
        "charge",
    ]

    for size in sizes:
        products = make_products(size)
        prefixes = rng.choices(candidate_prefixes, k=queries_per_rep)

        results.append(benchmark_trie_suggest(products, prefixes, repetitions))
        results.append(benchmark_naive_prefix_scan(products, prefixes, repetitions))

    return results


def build_theoretical_curve_from_anchor(
    sizes: list[int],
    anchor_n: int,
    anchor_ms: float,
    complexity: str,
) -> list[float]:
    if not sizes:
        return []

    if anchor_n <= 0:
        raise ValueError("anchor_n must be positive")

    if complexity == "O(1)":
        return [anchor_ms for _ in sizes]

    if complexity == "O(n)":
        return [anchor_ms * (n / anchor_n) for n in sizes]

    raise ValueError(f"Unsupported complexity: {complexity}")