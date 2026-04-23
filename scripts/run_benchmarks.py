from __future__ import annotations

from pathlib import Path
import csv
import sys
import time

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from ecommerce_stream.experiments.benchmark_bloom import run_bloom_benchmarks
from ecommerce_stream.experiments.benchmark_bloom_params import run_bloom_param_sweep
from ecommerce_stream.experiments.benchmark_cms import run_cms_benchmarks
from ecommerce_stream.experiments.benchmark_cms_params import run_cms_param_sweep
from ecommerce_stream.experiments.benchmark_indexes import run_index_benchmarks
from ecommerce_stream.experiments.benchmark_trie import run_trie_benchmarks


BENCHMARK_MODE = "heavy"  # change to: "fast", "final", or "heavy"


def get_benchmark_config(mode: str) -> dict[str, int | list[int] | list[float] | float]:
    mode = mode.lower().strip()

    if mode == "fast":
        return {
            "index_sizes": [1_000, 5_000, 10_000],
            "trie_sizes": [1_000, 5_000, 10_000],
            "bloom_sizes": [1_000, 5_000, 10_000],
            "cms_sizes": [1_000, 5_000, 10_000],
            "index_lookups_per_run": 300,
            "trie_queries_per_run": 100,
            "bloom_query_count": 500,
            "cms_distinct_keys": 500,
            "repetitions": 5,
            "bloom_false_positive_target": 0.01,
            "cms_width": 1000,
            "cms_depth": 5,
            "bloom_param_dataset_size": 10_000,
            "bloom_param_targets": [0.1, 0.05, 0.01, 0.001],
            "cms_param_dataset_size": 10_000,
            "cms_param_widths": [500, 1000, 2000, 4000],
        }

    if mode == "final":
        return {
            "index_sizes": [1_000, 10_000, 100_000, 1_000_000],
            "trie_sizes": [1_000, 5_000, 10_000],
            "bloom_sizes": [1_000, 10_000, 100_000, 1_000_000],
            "cms_sizes": [1_000, 10_000, 100_000, 1_000_000],
            "index_lookups_per_run": 1_000,
            "trie_queries_per_run": 200,
            "bloom_query_count": 1_000,
            "cms_distinct_keys": 1000,
            "repetitions": 10,
            "bloom_false_positive_target": 0.01,
            "cms_width": 2000,
            "cms_depth": 5,
            "bloom_param_dataset_size": 1_000_000,
            "bloom_param_targets": [0.1, 0.05, 0.01, 0.001],
            "cms_param_dataset_size": 1_000_000,
            "cms_param_widths": [500, 1000, 2000, 4000],
        }

    if mode == "heavy":
        # Modo de escala extendida:
        # - 10M para index/bloom/cms
        # - 100K para trie
        # - presupuesto experimental ajustado para que siga siendo ejecutable
        return {
            "index_sizes": [1_000, 10_000, 100_000, 1_000_000, 10_000_000],
            "trie_sizes": [1_000, 10_000, 50_000, 100_000],
            "bloom_sizes": [1_000, 10_000, 100_000, 1_000_000, 10_000_000],
            "cms_sizes": [1_000, 10_000, 100_000, 1_000_000, 10_000_000],
            "index_lookups_per_run": 1_000,
            "trie_queries_per_run": 100,
            "bloom_query_count": 2_000,
            "cms_distinct_keys": 2000,
            "repetitions": 10,
            "bloom_false_positive_target": 0.01,
            "cms_width": 4000,
            "cms_depth": 5,
            "bloom_param_dataset_size": 10_000_000,
            "bloom_param_targets": [0.1, 0.05, 0.01, 0.001],
            "cms_param_dataset_size": 10_000_000,
            "cms_param_widths": [500, 1000, 2000, 4000],
        }

    raise ValueError(f"Unknown BENCHMARK_MODE: {mode}")


def write_results_csv(output_path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    config = get_benchmark_config(BENCHMARK_MODE)

    index_sizes = list(config["index_sizes"])
    trie_sizes = list(config["trie_sizes"])
    bloom_sizes = list(config["bloom_sizes"])
    cms_sizes = list(config["cms_sizes"])

    index_lookups_per_run = int(config["index_lookups_per_run"])
    trie_queries_per_run = int(config["trie_queries_per_run"])
    bloom_query_count = int(config["bloom_query_count"])
    cms_distinct_keys = int(config["cms_distinct_keys"])
    repetitions = int(config["repetitions"])
    bloom_false_positive_target = float(config["bloom_false_positive_target"])
    cms_width = int(config["cms_width"])
    cms_depth = int(config["cms_depth"])
    bloom_param_dataset_size = int(config["bloom_param_dataset_size"])
    bloom_param_targets = list(config["bloom_param_targets"])
    cms_param_dataset_size = int(config["cms_param_dataset_size"])
    cms_param_widths = list(config["cms_param_widths"])

    print("\n=== BENCHMARK CONFIG ===")
    print(f"Mode: {BENCHMARK_MODE}")
    print(f"Index sizes: {index_sizes}")
    print(f"Trie sizes: {trie_sizes}")
    print(f"Bloom sizes: {bloom_sizes}")
    print(f"CMS sizes: {cms_sizes}")
    print(f"Index lookups/run: {index_lookups_per_run}")
    print(f"Trie queries/run: {trie_queries_per_run}")
    print(f"Bloom query count: {bloom_query_count}")
    print(f"CMS distinct keys: {cms_distinct_keys}")
    print(f"Repetitions: {repetitions}")
    print(f"Bloom FP target: {bloom_false_positive_target}")
    print(f"CMS width/depth: {cms_width}/{cms_depth}")

    # ---------------- INDEX ----------------
    print("\n=== RUNNING INDEX BENCHMARKS ===")
    t0 = time.perf_counter()
    index_results = run_index_benchmarks(
        sizes=index_sizes,
        lookups_per_run=index_lookups_per_run,
        repetitions=repetitions,
        seed=42,
    )
    print(f"Index benchmarks finished in {time.perf_counter() - t0:.2f}s")

    index_rows = []
    for result in index_results:
        row = {
            "benchmark_mode": BENCHMARK_MODE,
            "structure_name": result.structure_name,
            "dataset_size": result.dataset_size,
            "mean_ms": round(result.mean_ms, 4),
            "std_ms": round(result.std_ms, 4),
            "repetitions": result.repetitions,
            "lookups_per_rep": result.lookups_per_rep,
        }
        index_rows.append(row)
        print(row)

    write_results_csv(
        PROJECT_ROOT / "reports" / "figures" / f"benchmark_indexes_{BENCHMARK_MODE}.csv",
        index_rows,
        ["benchmark_mode", "structure_name", "dataset_size", "mean_ms", "std_ms", "repetitions", "lookups_per_rep"],
    )

    # ---------------- TRIE ----------------
    print("\n=== RUNNING TRIE BENCHMARKS ===")
    t0 = time.perf_counter()
    trie_results = run_trie_benchmarks(
        sizes=trie_sizes,
        queries_per_run=trie_queries_per_run,
        repetitions=repetitions,
        seed=42,
    )
    print(f"Trie benchmarks finished in {time.perf_counter() - t0:.2f}s")

    trie_rows = []
    for result in trie_results:
        row = {
            "benchmark_mode": BENCHMARK_MODE,
            "structure_name": result.structure_name,
            "dataset_size": result.dataset_size,
            "mean_ms": round(result.mean_ms, 4),
            "std_ms": round(result.std_ms, 4),
            "repetitions": result.repetitions,
            "queries_per_rep": result.queries_per_rep,
        }
        trie_rows.append(row)
        print(row)

    write_results_csv(
        PROJECT_ROOT / "reports" / "figures" / f"benchmark_trie_{BENCHMARK_MODE}.csv",
        trie_rows,
        ["benchmark_mode", "structure_name", "dataset_size", "mean_ms", "std_ms", "repetitions", "queries_per_rep"],
    )

    # ---------------- BLOOM ----------------
    print("\n=== RUNNING BLOOM BENCHMARKS ===")
    t0 = time.perf_counter()
    bloom_results = run_bloom_benchmarks(
        sizes=bloom_sizes,
        query_count=bloom_query_count,
        repetitions=repetitions,
        false_positive_target=bloom_false_positive_target,
    )
    print(f"Bloom benchmarks finished in {time.perf_counter() - t0:.2f}s")

    bloom_rows = []
    for result in bloom_results:
        row = {
            "benchmark_mode": BENCHMARK_MODE,
            "structure_name": result.structure_name,
            "dataset_size": result.dataset_size,
            "phase": result.phase,
            "mean_ms": round(result.mean_ms, 4),
            "std_ms": round(result.std_ms, 4),
            "repetitions": result.repetitions,
            "operations_per_rep": result.operations_per_rep,
            "false_positive_rate": None if result.false_positive_rate is None else round(result.false_positive_rate, 6),
            "memory_bytes": result.memory_bytes,
        }
        bloom_rows.append(row)
        print(row)

    write_results_csv(
        PROJECT_ROOT / "reports" / "figures" / f"benchmark_bloom_{BENCHMARK_MODE}.csv",
        bloom_rows,
        [
            "benchmark_mode", "structure_name", "dataset_size", "phase",
            "mean_ms", "std_ms", "repetitions", "operations_per_rep",
            "false_positive_rate", "memory_bytes"
        ],
    )

    # ---------------- CMS ----------------
    print("\n=== RUNNING CMS BENCHMARKS ===")
    t0 = time.perf_counter()
    cms_results = run_cms_benchmarks(
        sizes=cms_sizes,
        repetitions=repetitions,
        distinct_keys=cms_distinct_keys,
        width=cms_width,
        depth=cms_depth,
        seed=42,
    )
    print(f"CMS benchmarks finished in {time.perf_counter() - t0:.2f}s")

    cms_rows = []
    for result in cms_results:
        row = {
            "benchmark_mode": BENCHMARK_MODE,
            "structure_name": result.structure_name,
            "dataset_size": result.dataset_size,
            "phase": result.phase,
            "mean_ms": round(result.mean_ms, 4),
            "std_ms": round(result.std_ms, 4),
            "repetitions": result.repetitions,
            "operations_per_rep": result.operations_per_rep,
            "memory_bytes": result.memory_bytes,
            "avg_absolute_error": None if result.avg_absolute_error is None else round(result.avg_absolute_error, 6),
            "avg_relative_error": None if result.avg_relative_error is None else round(result.avg_relative_error, 6),
        }
        cms_rows.append(row)
        print(row)

    write_results_csv(
        PROJECT_ROOT / "reports" / "figures" / f"benchmark_cms_{BENCHMARK_MODE}.csv",
        cms_rows,
        [
            "benchmark_mode", "structure_name", "dataset_size", "phase",
            "mean_ms", "std_ms", "repetitions", "operations_per_rep",
            "memory_bytes", "avg_absolute_error", "avg_relative_error"
        ],
    )

    # ---------------- BLOOM PARAM SWEEP ----------------
    print("\n=== RUNNING BLOOM PARAM SWEEP ===")
    t0 = time.perf_counter()
    bloom_param_results = run_bloom_param_sweep(
        dataset_size=bloom_param_dataset_size,
        false_positive_targets=bloom_param_targets,
        query_count=bloom_query_count,
        repetitions=repetitions,
    )
    print(f"Bloom param sweep finished in {time.perf_counter() - t0:.2f}s")

    bloom_param_rows = []
    for result in bloom_param_results:
        row = {
            "benchmark_mode": BENCHMARK_MODE,
            "dataset_size": result.dataset_size,
            "false_positive_target": result.false_positive_target,
            "mean_query_ms": round(result.mean_query_ms, 4),
            "std_query_ms": round(result.std_query_ms, 4),
            "repetitions": result.repetitions,
            "queries_per_rep": result.queries_per_rep,
            "measured_false_positive_rate": round(result.measured_false_positive_rate, 6),
            "memory_bytes": result.memory_bytes,
            "num_bits": result.num_bits,
            "num_hashes": result.num_hashes,
        }
        bloom_param_rows.append(row)

    write_results_csv(
        PROJECT_ROOT / "reports" / "figures" / f"benchmark_bloom_params_{BENCHMARK_MODE}.csv",
        bloom_param_rows,
        [
            "benchmark_mode", "dataset_size", "false_positive_target",
            "mean_query_ms", "std_query_ms", "repetitions", "queries_per_rep",
            "measured_false_positive_rate", "memory_bytes", "num_bits", "num_hashes"
        ],
    )

    # ---------------- CMS PARAM SWEEP ----------------
    print("\n=== RUNNING CMS PARAM SWEEP ===")
    t0 = time.perf_counter()
    cms_param_results = run_cms_param_sweep(
        dataset_size=cms_param_dataset_size,
        widths=cms_param_widths,
        depth=cms_depth,
        distinct_keys=cms_distinct_keys,
        repetitions=repetitions,
        seed=42,
    )
    print(f"CMS param sweep finished in {time.perf_counter() - t0:.2f}s")

    cms_param_rows = []
    for result in cms_param_results:
        row = {
            "benchmark_mode": BENCHMARK_MODE,
            "dataset_size": result.dataset_size,
            "distinct_keys": result.distinct_keys,
            "width": result.width,
            "depth": result.depth,
            "mean_update_ms": round(result.mean_update_ms, 4),
            "std_update_ms": round(result.std_update_ms, 4),
            "repetitions": result.repetitions,
            "operations_per_rep": result.operations_per_rep,
            "memory_bytes": result.memory_bytes,
            "avg_absolute_error": round(result.avg_absolute_error, 6),
            "avg_relative_error": round(result.avg_relative_error, 6),
        }
        cms_param_rows.append(row)

    write_results_csv(
        PROJECT_ROOT / "reports" / "figures" / f"benchmark_cms_params_{BENCHMARK_MODE}.csv",
        cms_param_rows,
        [
            "benchmark_mode", "dataset_size", "distinct_keys", "width", "depth",
            "mean_update_ms", "std_update_ms", "repetitions", "operations_per_rep",
            "memory_bytes", "avg_absolute_error", "avg_relative_error"
        ],
    )

    print("\n[OK] All benchmark CSV files generated.")


if __name__ == "__main__":
    main()