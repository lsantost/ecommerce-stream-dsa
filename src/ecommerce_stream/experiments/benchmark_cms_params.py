from __future__ import annotations

import random
import statistics
import sys
import time
from dataclasses import dataclass

from ecommerce_stream.data_structures.count_min_sketch import CountMinSketch


@dataclass(slots=True)
class CMSParamSweepResult:
    dataset_size: int
    distinct_keys: int
    width: int
    depth: int
    mean_update_ms: float
    std_update_ms: float
    repetitions: int
    operations_per_rep: int
    memory_bytes: int
    avg_absolute_error: float
    avg_relative_error: float


def make_stream_keys(
    n_events: int,
    distinct_keys: int,
    seed: int = 42,
) -> list[str]:
    rng = random.Random(seed)
    keys = [f"product-{i}" for i in range(distinct_keys)]
    weights = [1 / (i + 1) for i in range(distinct_keys)]
    return rng.choices(keys, weights=weights, k=n_events)


def estimate_cms_memory(cms: CountMinSketch) -> int:
    size = sys.getsizeof(cms.table)
    for row in cms.table:
        size += sys.getsizeof(row)
    return size


def run_cms_param_sweep(
    dataset_size: int,
    widths: list[int],
    depth: int = 5,
    distinct_keys: int = 1000,
    repetitions: int = 10,
    seed: int = 42,
) -> list[CMSParamSweepResult]:
    stream_keys = make_stream_keys(
        n_events=dataset_size,
        distinct_keys=distinct_keys,
        seed=seed,
    )

    results: list[CMSParamSweepResult] = []

    for width in widths:
        timings = []
        cms_for_error: CountMinSketch | None = None

        for _ in range(repetitions):
            cms = CountMinSketch(width=width, depth=depth)

            start = time.perf_counter()
            for key in stream_keys:
                cms.update(key, 1)
            elapsed_ms = (time.perf_counter() - start) * 1000
            timings.append(elapsed_ms)

            cms_for_error = cms

        assert cms_for_error is not None

        exact_counts: dict[str, int] = {}
        for key in stream_keys:
            exact_counts[key] = exact_counts.get(key, 0) + 1

        abs_errors: list[float] = []
        rel_errors: list[float] = []

        for key, exact_value in exact_counts.items():
            estimate = cms_for_error.estimate(key)
            abs_error = abs(estimate - exact_value)
            rel_error = abs_error / exact_value if exact_value > 0 else 0.0
            abs_errors.append(abs_error)
            rel_errors.append(rel_error)

        results.append(
            CMSParamSweepResult(
                dataset_size=dataset_size,
                distinct_keys=distinct_keys,
                width=width,
                depth=depth,
                mean_update_ms=statistics.mean(timings),
                std_update_ms=statistics.pstdev(timings) if len(timings) > 1 else 0.0,
                repetitions=repetitions,
                operations_per_rep=len(stream_keys),
                memory_bytes=estimate_cms_memory(cms_for_error),
                avg_absolute_error=statistics.mean(abs_errors) if abs_errors else 0.0,
                avg_relative_error=statistics.mean(rel_errors) if rel_errors else 0.0,
            )
        )

    return results