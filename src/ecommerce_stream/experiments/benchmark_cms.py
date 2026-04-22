from __future__ import annotations

import random
import statistics
import sys
import time
from dataclasses import dataclass

from ecommerce_stream.data_structures.count_min_sketch import CountMinSketch


@dataclass(slots=True)
class CMSBenchmarkResult:
    structure_name: str
    dataset_size: int
    phase: str                  # update or error
    mean_ms: float
    std_ms: float
    repetitions: int
    operations_per_rep: int
    memory_bytes: int
    avg_absolute_error: float | None
    avg_relative_error: float | None


def make_stream_keys(
    n_events: int,
    distinct_keys: int = 1000,
    seed: int = 42,
) -> list[str]:
    """
    Generate a skewed stream of keys using a heavy-tail-ish distribution.
    """
    rng = random.Random(seed)
    keys = [f"product-{i}" for i in range(distinct_keys)]
    weights = [1 / (i + 1) for i in range(distinct_keys)]
    return rng.choices(keys, weights=weights, k=n_events)


def estimate_dict_memory(counts: dict[str, int]) -> int:
    """
    Rough relative memory estimate for exact dict counting.
    """
    return (
        sys.getsizeof(counts)
        + sum(sys.getsizeof(k) + sys.getsizeof(v) for k, v in counts.items())
    )


def benchmark_cms_update(
    stream_keys: list[str],
    width: int = 2000,
    depth: int = 5,
    repetitions: int = 5,
) -> CMSBenchmarkResult:
    timings = []
    cms_memory_bytes = 0

    for _ in range(repetitions):
        cms = CountMinSketch(width=width, depth=depth)

        start = time.perf_counter()
        for key in stream_keys:
            cms.update(key, 1)
        elapsed_ms = (time.perf_counter() - start) * 1000
        timings.append(elapsed_ms)

        cms_memory_bytes = sys.getsizeof(cms.table)
        for row in cms.table:
            cms_memory_bytes += sys.getsizeof(row)

    return CMSBenchmarkResult(
        structure_name="count_min_sketch",
        dataset_size=len(stream_keys),
        phase="update",
        mean_ms=statistics.mean(timings),
        std_ms=statistics.pstdev(timings) if len(timings) > 1 else 0.0,
        repetitions=repetitions,
        operations_per_rep=len(stream_keys),
        memory_bytes=cms_memory_bytes,
        avg_absolute_error=None,
        avg_relative_error=None,
    )


def benchmark_dict_update(
    stream_keys: list[str],
    repetitions: int = 5,
) -> CMSBenchmarkResult:
    timings = []
    dict_memory_bytes = 0

    for _ in range(repetitions):
        counts: dict[str, int] = {}

        start = time.perf_counter()
        for key in stream_keys:
            counts[key] = counts.get(key, 0) + 1
        elapsed_ms = (time.perf_counter() - start) * 1000
        timings.append(elapsed_ms)

        dict_memory_bytes = estimate_dict_memory(counts)

    return CMSBenchmarkResult(
        structure_name="python_dict",
        dataset_size=len(stream_keys),
        phase="update",
        mean_ms=statistics.mean(timings),
        std_ms=statistics.pstdev(timings) if len(timings) > 1 else 0.0,
        repetitions=repetitions,
        operations_per_rep=len(stream_keys),
        memory_bytes=dict_memory_bytes,
        avg_absolute_error=None,
        avg_relative_error=None,
    )


def benchmark_cms_error(
    stream_keys: list[str],
    width: int = 2000,
    depth: int = 5,
) -> CMSBenchmarkResult:
    """
    Build exact counts and CMS once, then compute error metrics over the exact keys.
    """
    cms = CountMinSketch(width=width, depth=depth)
    exact_counts: dict[str, int] = {}

    for key in stream_keys:
        cms.update(key, 1)
        exact_counts[key] = exact_counts.get(key, 0) + 1

    abs_errors: list[float] = []
    rel_errors: list[float] = []

    for key, exact_value in exact_counts.items():
        estimate = cms.estimate(key)
        abs_error = abs(estimate - exact_value)
        rel_error = abs_error / exact_value if exact_value > 0 else 0.0

        abs_errors.append(abs_error)
        rel_errors.append(rel_error)

    cms_memory_bytes = sys.getsizeof(cms.table)
    for row in cms.table:
        cms_memory_bytes += sys.getsizeof(row)

    return CMSBenchmarkResult(
        structure_name="count_min_sketch",
        dataset_size=len(stream_keys),
        phase="error",
        mean_ms=0.0,
        std_ms=0.0,
        repetitions=1,
        operations_per_rep=len(exact_counts),
        memory_bytes=cms_memory_bytes,
        avg_absolute_error=statistics.mean(abs_errors) if abs_errors else 0.0,
        avg_relative_error=statistics.mean(rel_errors) if rel_errors else 0.0,
    )


def run_cms_benchmarks(
    sizes: list[int],
    repetitions: int = 5,
    distinct_keys: int = 1000,
    width: int = 2000,
    depth: int = 5,
    seed: int = 42,
) -> list[CMSBenchmarkResult]:
    results: list[CMSBenchmarkResult] = []

    for size in sizes:
        stream_keys = make_stream_keys(
            n_events=size,
            distinct_keys=min(distinct_keys, max(100, size // 5)),
            seed=seed,
        )

        results.append(
            benchmark_cms_update(
                stream_keys=stream_keys,
                width=width,
                depth=depth,
                repetitions=repetitions,
            )
        )
        results.append(
            benchmark_dict_update(
                stream_keys=stream_keys,
                repetitions=repetitions,
            )
        )
        results.append(
            benchmark_cms_error(
                stream_keys=stream_keys,
                width=width,
                depth=depth,
            )
        )

    return results