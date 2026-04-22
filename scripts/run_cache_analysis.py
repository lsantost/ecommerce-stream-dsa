from __future__ import annotations

from pathlib import Path
import csv
import sys

import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from ecommerce_stream.experiments.cache_analysis import run_cache_analysis


def write_results_csv(output_path: Path, rows: list[dict[str, object]]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "workload_size",
        "cache_capacity",
        "distinct_products",
        "total_queries",
        "hits",
        "misses",
        "hit_rate",
    ]

    with open(output_path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def plot_hit_rate(rows: list[dict[str, object]], output_png: Path) -> None:
    output_png.parent.mkdir(parents=True, exist_ok=True)

    grouped: dict[int, list[dict[str, object]]] = {}
    for row in rows:
        capacity = int(row["cache_capacity"])
        grouped.setdefault(capacity, []).append(row)

    for series in grouped.values():
        series.sort(key=lambda r: int(r["workload_size"]))

    plt.figure(figsize=(10, 6))

    for capacity, series in grouped.items():
        x = [int(r["workload_size"]) for r in series]
        y = [float(r["hit_rate"]) for r in series]
        plt.plot(x, y, marker="o", label=f"capacity={capacity}")

    plt.xscale("log")
    plt.xlabel("Workload size (queries)")
    plt.ylabel("Cache hit rate")
    plt.title("Cache Analysis: Hit Rate under Repeated Query Workloads")
    plt.legend()
    plt.grid(True, which="both", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(output_png, dpi=200)
    plt.close()


def plot_hits_vs_misses(rows: list[dict[str, object]], output_png: Path) -> None:
    output_png.parent.mkdir(parents=True, exist_ok=True)

    rows = sorted(rows, key=lambda r: (int(r["cache_capacity"]), int(r["workload_size"])))
    labels = [f"C{r['cache_capacity']}-W{r['workload_size']}" for r in rows]
    hits = [int(r["hits"]) for r in rows]
    misses = [int(r["misses"]) for r in rows]

    x = range(len(labels))

    plt.figure(figsize=(12, 6))
    plt.bar(x, hits, label="hits")
    plt.bar(x, misses, bottom=hits, label="misses")
    plt.xticks(list(x), labels, rotation=45, ha="right")
    plt.ylabel("Queries")
    plt.title("Cache Analysis: Hits vs Misses")
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_png, dpi=200)
    plt.close()


def main() -> None:
    distinct_products = 1000
    workload_sizes = [1_000, 5_000, 10_000]
    cache_capacities = [50, 200]

    print("\n=== RUNNING CACHE ANALYSIS ===")
    print(f"Distinct products: {distinct_products}")
    print(f"Workload sizes: {workload_sizes}")
    print(f"Cache capacities: {cache_capacities}")

    results = run_cache_analysis(
        distinct_products=distinct_products,
        workload_sizes=workload_sizes,
        cache_capacities=cache_capacities,
        seed=42,
    )

    rows: list[dict[str, object]] = []
    for result in results:
        row = {
            "workload_size": result.workload_size,
            "cache_capacity": result.cache_capacity,
            "distinct_products": result.distinct_products,
            "total_queries": result.total_queries,
            "hits": result.hits,
            "misses": result.misses,
            "hit_rate": round(result.hit_rate, 6),
        }
        rows.append(row)
        print(row)

    csv_output = PROJECT_ROOT / "reports" / "figures" / "cache_analysis.csv"
    hit_rate_png = PROJECT_ROOT / "reports" / "figures" / "cache_hit_rate.png"
    hits_misses_png = PROJECT_ROOT / "reports" / "figures" / "cache_hits_vs_misses.png"

    write_results_csv(csv_output, rows)
    plot_hit_rate(rows, hit_rate_png)
    plot_hits_vs_misses(rows, hits_misses_png)

    print(f"\n[OK] CSV saved to: {csv_output}")
    print(f"[OK] Hit-rate chart saved to: {hit_rate_png}")
    print(f"[OK] Hits-vs-misses chart saved to: {hits_misses_png}")


if __name__ == "__main__":
    main()