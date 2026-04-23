from __future__ import annotations

import random
import tracemalloc
from dataclasses import dataclass

from ecommerce_stream.data_structures.bloom_filter import BloomFilter
from ecommerce_stream.data_structures.count_min_sketch import CountMinSketch


@dataclass(slots=True)
class MemoryAnalysisResult:
    structure_name: str
    dataset_size: int
    scenario: str
    current_bytes: int
    peak_bytes: int


def make_ids(n: int, prefix: str) -> list[str]:
    return [f"{prefix}-{i}" for i in range(n)]


def make_stream_keys(
    n_events: int,
    distinct_keys: int = 1000,
    seed: int = 42,
) -> list[str]:
    rng = random.Random(seed)
    keys = [f"product-{i}" for i in range(distinct_keys)]
    weights = [1 / (i + 1) for i in range(distinct_keys)]
    return rng.choices(keys, weights=weights, k=n_events)


def measure_bloom_memory(
    dataset_size: int,
    false_positive_rate: float = 0.01,
) -> MemoryAnalysisResult:
    ids = make_ids(dataset_size, "seen")

    tracemalloc.start()

    bloom = BloomFilter(
        expected_items=dataset_size,
        false_positive_rate=false_positive_rate,
    )
    for item in ids:
        bloom.add(item)

    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return MemoryAnalysisResult(
        structure_name="bloom_filter",
        dataset_size=dataset_size,
        scenario="membership",
        current_bytes=current,
        peak_bytes=peak,
    )


def measure_set_memory(dataset_size: int) -> MemoryAnalysisResult:
    ids = make_ids(dataset_size, "seen")

    tracemalloc.start()

    exact_set: set[str] = set()
    for item in ids:
        exact_set.add(item)

    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return MemoryAnalysisResult(
        structure_name="python_set",
        dataset_size=dataset_size,
        scenario="membership",
        current_bytes=current,
        peak_bytes=peak,
    )


def measure_cms_memory(
    dataset_size: int,
    distinct_keys: int = 1000,
    width: int = 2000,
    depth: int = 5,
    seed: int = 42,
) -> MemoryAnalysisResult:
    stream_keys = make_stream_keys(
        n_events=dataset_size,
        distinct_keys=min(distinct_keys, max(100, dataset_size // 5)),
        seed=seed,
    )

    tracemalloc.start()

    cms = CountMinSketch(width=width, depth=depth)
    for key in stream_keys:
        cms.update(key, 1)

    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return MemoryAnalysisResult(
        structure_name="count_min_sketch",
        dataset_size=dataset_size,
        scenario="frequency_counting",
        current_bytes=current,
        peak_bytes=peak,
    )


def measure_dict_count_memory(
    dataset_size: int,
    distinct_keys: int = 1000,
    seed: int = 42,
) -> MemoryAnalysisResult:
    stream_keys = make_stream_keys(
        n_events=dataset_size,
        distinct_keys=min(distinct_keys, max(100, dataset_size // 5)),
        seed=seed,
    )

    tracemalloc.start()

    counts: dict[str, int] = {}
    for key in stream_keys:
        counts[key] = counts.get(key, 0) + 1

    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return MemoryAnalysisResult(
        structure_name="python_dict",
        dataset_size=dataset_size,
        scenario="frequency_counting",
        current_bytes=current,
        peak_bytes=peak,
    )


def run_memory_analysis(
    general_sizes: list[int],
    extended_sizes: list[int],
    bloom_false_positive_rate: float = 0.01,
    cms_distinct_keys: int = 1000,
    cms_width: int = 2000,
    cms_depth: int = 5,
    seed: int = 42,
) -> list[MemoryAnalysisResult]:
    """
    Estrategia final recomendada:
    - análisis general hasta 100K para estructuras tradicionales / exactas
    - Bloom y CMS sí escalan hasta 1M porque allí el insight sí vale la pena
    """
    results: list[MemoryAnalysisResult] = []

    # Comparaciones generales: exact set y exact dict
    for size in general_sizes:
        results.append(measure_set_memory(dataset_size=size))
        results.append(
            measure_dict_count_memory(
                dataset_size=size,
                distinct_keys=cms_distinct_keys,
                seed=seed,
            )
        )

    # Comparaciones extendidas: Bloom y CMS
    for size in extended_sizes:
        results.append(
            measure_bloom_memory(
                dataset_size=size,
                false_positive_rate=bloom_false_positive_rate,
            )
        )
        results.append(
            measure_cms_memory(
                dataset_size=size,
                distinct_keys=cms_distinct_keys,
                width=cms_width,
                depth=cms_depth,
                seed=seed,
            )
        )

    return results