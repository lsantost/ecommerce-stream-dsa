from __future__ import annotations

import statistics
import sys
import time
from dataclasses import dataclass

from ecommerce_stream.data_structures.bloom_filter import BloomFilter


@dataclass(slots=True)
class BloomBenchmarkResult:
    structure_name: str
    dataset_size: int
    phase: str                  # insert or query
    mean_ms: float
    std_ms: float
    repetitions: int
    operations_per_rep: int
    false_positive_rate: float | None
    memory_bytes: int


def make_ids(n: int, prefix: str) -> list[str]:
    return [f"{prefix}-{i}" for i in range(n)]


def estimate_python_set_memory(items: list[str], exact_set: set[str]) -> int:
    """
    Rough memory estimate:
    - container size
    - plus sizes of strings
    This is not perfect, but good enough for relative comparison.
    """
    return sys.getsizeof(exact_set) + sum(sys.getsizeof(item) for item in items)


def benchmark_bloom_insert(
    seen_ids: list[str],
    repetitions: int = 5,
    false_positive_target: float = 0.01,
) -> BloomBenchmarkResult:
    timings = []
    bloom_memory_bytes = 0

    for _ in range(repetitions):
        bloom = BloomFilter(
            expected_items=len(seen_ids),
            false_positive_rate=false_positive_target,
        )

        start = time.perf_counter()
        for item in seen_ids:
            bloom.add(item)
        elapsed_ms = (time.perf_counter() - start) * 1000
        timings.append(elapsed_ms)

        bloom_memory_bytes = bloom.bit_array_size_bytes()

    return BloomBenchmarkResult(
        structure_name="bloom_filter",
        dataset_size=len(seen_ids),
        phase="insert",
        mean_ms=statistics.mean(timings),
        std_ms=statistics.pstdev(timings) if len(timings) > 1 else 0.0,
        repetitions=repetitions,
        operations_per_rep=len(seen_ids),
        false_positive_rate=None,
        memory_bytes=bloom_memory_bytes,
    )


def benchmark_set_insert(
    seen_ids: list[str],
    repetitions: int = 5,
) -> BloomBenchmarkResult:
    timings = []
    set_memory_bytes = 0

    for _ in range(repetitions):
        exact_set: set[str] = set()

        start = time.perf_counter()
        for item in seen_ids:
            exact_set.add(item)
        elapsed_ms = (time.perf_counter() - start) * 1000
        timings.append(elapsed_ms)

        set_memory_bytes = estimate_python_set_memory(seen_ids, exact_set)

    return BloomBenchmarkResult(
        structure_name="python_set",
        dataset_size=len(seen_ids),
        phase="insert",
        mean_ms=statistics.mean(timings),
        std_ms=statistics.pstdev(timings) if len(timings) > 1 else 0.0,
        repetitions=repetitions,
        operations_per_rep=len(seen_ids),
        false_positive_rate=None,
        memory_bytes=set_memory_bytes,
    )


def benchmark_bloom_query(
    seen_ids: list[str],
    unseen_ids: list[str],
    repetitions: int = 5,
    false_positive_target: float = 0.01,
) -> BloomBenchmarkResult:
    timings = []
    measured_fp_rate = 0.0
    bloom_memory_bytes = 0

    bloom = BloomFilter(
        expected_items=len(seen_ids),
        false_positive_rate=false_positive_target,
    )
    for item in seen_ids:
        bloom.add(item)

    false_positives = sum(1 for item in unseen_ids if bloom.might_contain(item))
    measured_fp_rate = false_positives / len(unseen_ids) if unseen_ids else 0.0
    bloom_memory_bytes = bloom.bit_array_size_bytes()

    for _ in range(repetitions):
        start = time.perf_counter()
        for item in unseen_ids:
            _ = bloom.might_contain(item)
        elapsed_ms = (time.perf_counter() - start) * 1000
        timings.append(elapsed_ms)

    return BloomBenchmarkResult(
        structure_name="bloom_filter",
        dataset_size=len(seen_ids),
        phase="query",
        mean_ms=statistics.mean(timings),
        std_ms=statistics.pstdev(timings) if len(timings) > 1 else 0.0,
        repetitions=repetitions,
        operations_per_rep=len(unseen_ids),
        false_positive_rate=measured_fp_rate,
        memory_bytes=bloom_memory_bytes,
    )


def benchmark_set_query(
    seen_ids: list[str],
    unseen_ids: list[str],
    repetitions: int = 5,
) -> BloomBenchmarkResult:
    timings = []

    exact_set = set(seen_ids)
    set_memory_bytes = estimate_python_set_memory(seen_ids, exact_set)

    for _ in range(repetitions):
        start = time.perf_counter()
        for item in unseen_ids:
            _ = item in exact_set
        elapsed_ms = (time.perf_counter() - start) * 1000
        timings.append(elapsed_ms)

    return BloomBenchmarkResult(
        structure_name="python_set",
        dataset_size=len(seen_ids),
        phase="query",
        mean_ms=statistics.mean(timings),
        std_ms=statistics.pstdev(timings) if len(timings) > 1 else 0.0,
        repetitions=repetitions,
        operations_per_rep=len(unseen_ids),
        false_positive_rate=0.0,
        memory_bytes=set_memory_bytes,
    )


def run_bloom_benchmarks(
    sizes: list[int],
    query_count: int = 1000,
    repetitions: int = 5,
    false_positive_target: float = 0.01,
) -> list[BloomBenchmarkResult]:
    results: list[BloomBenchmarkResult] = []

    for size in sizes:
        seen_ids = make_ids(size, "seen")
        unseen_ids = make_ids(min(query_count, size), "unseen")

        results.append(
            benchmark_bloom_insert(
                seen_ids=seen_ids,
                repetitions=repetitions,
                false_positive_target=false_positive_target,
            )
        )
        results.append(
            benchmark_set_insert(
                seen_ids=seen_ids,
                repetitions=repetitions,
            )
        )
        results.append(
            benchmark_bloom_query(
                seen_ids=seen_ids,
                unseen_ids=unseen_ids,
                repetitions=repetitions,
                false_positive_target=false_positive_target,
            )
        )
        results.append(
            benchmark_set_query(
                seen_ids=seen_ids,
                unseen_ids=unseen_ids,
                repetitions=repetitions,
            )
        )

    return results