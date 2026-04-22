from __future__ import annotations

import statistics
import time
from dataclasses import dataclass

from ecommerce_stream.data_structures.bloom_filter import BloomFilter


@dataclass(slots=True)
class BloomParamSweepResult:
    dataset_size: int
    false_positive_target: float
    mean_query_ms: float
    std_query_ms: float
    repetitions: int
    queries_per_rep: int
    measured_false_positive_rate: float
    memory_bytes: int
    num_bits: int
    num_hashes: int


def make_ids(n: int, prefix: str) -> list[str]:
    return [f"{prefix}-{i}" for i in range(n)]


def run_bloom_param_sweep(
    dataset_size: int,
    false_positive_targets: list[float],
    query_count: int = 1000,
    repetitions: int = 10,
) -> list[BloomParamSweepResult]:
    seen_ids = make_ids(dataset_size, "seen")
    unseen_ids = make_ids(query_count, "unseen")

    results: list[BloomParamSweepResult] = []

    for fp_target in false_positive_targets:
        bloom = BloomFilter(
            expected_items=dataset_size,
            false_positive_rate=fp_target,
        )

        for item in seen_ids:
            bloom.add(item)

        false_positives = sum(1 for item in unseen_ids if bloom.might_contain(item))
        measured_fp_rate = false_positives / len(unseen_ids) if unseen_ids else 0.0

        timings = []
        for _ in range(repetitions):
            start = time.perf_counter()
            for item in unseen_ids:
                _ = bloom.might_contain(item)
            elapsed_ms = (time.perf_counter() - start) * 1000
            timings.append(elapsed_ms)

        results.append(
            BloomParamSweepResult(
                dataset_size=dataset_size,
                false_positive_target=fp_target,
                mean_query_ms=statistics.mean(timings),
                std_query_ms=statistics.pstdev(timings) if len(timings) > 1 else 0.0,
                repetitions=repetitions,
                queries_per_rep=len(unseen_ids),
                measured_false_positive_rate=measured_fp_rate,
                memory_bytes=bloom.bit_array_size_bytes(),
                num_bits=bloom.num_bits,
                num_hashes=bloom.num_hashes,
            )
        )

    return results