from __future__ import annotations

import heapq
import random
import statistics
import time
from dataclasses import dataclass


@dataclass(slots=True)
class ComplexityHeapResult:
    operation_name: str
    dataset_size: int
    mean_ms: float
    std_ms: float
    repetitions: int
    operations_per_rep: int


def make_priorities(n: int, seed: int = 42) -> list[int]:
    """
    Genera prioridades aleatorias.
    Menor valor = mayor prioridad.
    """
    rng = random.Random(seed)
    return [rng.randint(1, 3) for _ in range(n)]


def benchmark_heap_push(
    dataset_size: int,
    operations_per_rep: int = 1000,
    repetitions: int = 100,
    seed: int = 42,
) -> ComplexityHeapResult:
    timings: list[float] = []
    rng = random.Random(seed)

    for _ in range(repetitions):
        heap: list[tuple[int, int]] = []

        start = time.perf_counter()
        for i in range(operations_per_rep):
            priority = rng.randint(1, 3)
            heapq.heappush(heap, (priority, i))
        elapsed_ms = (time.perf_counter() - start) * 1000
        timings.append(elapsed_ms)

    return ComplexityHeapResult(
        operation_name="heap_push",
        dataset_size=dataset_size,
        mean_ms=statistics.mean(timings),
        std_ms=statistics.pstdev(timings) if len(timings) > 1 else 0.0,
        repetitions=repetitions,
        operations_per_rep=operations_per_rep,
    )


def benchmark_heap_pop(
    dataset_size: int,
    operations_per_rep: int = 1000,
    repetitions: int = 100,
    seed: int = 42,
) -> ComplexityHeapResult:
    timings: list[float] = []
    base_priorities = make_priorities(dataset_size, seed=seed)

    for _ in range(repetitions):
        heap = [(base_priorities[i], i) for i in range(dataset_size)]
        heapq.heapify(heap)

        pop_count = min(operations_per_rep, dataset_size)

        start = time.perf_counter()
        for _ in range(pop_count):
            heapq.heappop(heap)
        elapsed_ms = (time.perf_counter() - start) * 1000
        timings.append(elapsed_ms)

    return ComplexityHeapResult(
        operation_name="heap_pop",
        dataset_size=dataset_size,
        mean_ms=statistics.mean(timings),
        std_ms=statistics.pstdev(timings) if len(timings) > 1 else 0.0,
        repetitions=repetitions,
        operations_per_rep=min(operations_per_rep, dataset_size),
    )


def benchmark_heap_push_pop_mixed(
    dataset_size: int,
    operations_per_rep: int = 1000,
    repetitions: int = 100,
    seed: int = 42,
) -> ComplexityHeapResult:
    timings: list[float] = []
    rng = random.Random(seed)

    for _ in range(repetitions):
        heap: list[tuple[int, int]] = []
        # precarga inicial para no medir solo heap vacío
        for i in range(dataset_size):
            priority = rng.randint(1, 3)
            heapq.heappush(heap, (priority, i))

        start = time.perf_counter()
        for i in range(operations_per_rep):
            priority = rng.randint(1, 3)
            heapq.heappush(heap, (priority, dataset_size + i))
            heapq.heappop(heap)
        elapsed_ms = (time.perf_counter() - start) * 1000
        timings.append(elapsed_ms)

    return ComplexityHeapResult(
        operation_name="heap_push_pop_mixed",
        dataset_size=dataset_size,
        mean_ms=statistics.mean(timings),
        std_ms=statistics.pstdev(timings) if len(timings) > 1 else 0.0,
        repetitions=repetitions,
        operations_per_rep=operations_per_rep,
    )


def run_heap_complexity_analysis(
    sizes: list[int],
    operations_per_rep: int = 1000,
    repetitions: int = 100,
    seed: int = 42,
) -> list[ComplexityHeapResult]:
    results: list[ComplexityHeapResult] = []

    for size in sizes:
        results.append(
            benchmark_heap_push(
                dataset_size=size,
                operations_per_rep=operations_per_rep,
                repetitions=repetitions,
                seed=seed,
            )
        )
        results.append(
            benchmark_heap_pop(
                dataset_size=size,
                operations_per_rep=operations_per_rep,
                repetitions=repetitions,
                seed=seed,
            )
        )
        results.append(
            benchmark_heap_push_pop_mixed(
                dataset_size=size,
                operations_per_rep=operations_per_rep,
                repetitions=repetitions,
                seed=seed,
            )
        )

    return results


def build_theoretical_curve_from_anchor(
    sizes: list[int],
    anchor_n: int,
    anchor_ms: float,
    complexity: str,
) -> list[float]:
    """
    Curvas de referencia ancladas a un punto empírico.
    Soporta:
    - O(1)
    - O(log n)
    - O(n)
    """
    if not sizes:
        return []

    if anchor_n <= 0:
        raise ValueError("anchor_n must be positive")

    if complexity == "O(1)":
        return [anchor_ms for _ in sizes]

    if complexity == "O(log n)":
        import math
        base = math.log2(anchor_n)
        return [anchor_ms * (math.log2(n) / base) for n in sizes]

    if complexity == "O(n)":
        return [anchor_ms * (n / anchor_n) for n in sizes]

    raise ValueError(f"Unsupported complexity: {complexity}")