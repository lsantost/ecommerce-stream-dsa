from __future__ import annotations

from pathlib import Path
import csv
import sys

import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from ecommerce_stream.experiments.complexity_heap import (
    build_theoretical_curve_from_anchor,
    run_heap_complexity_analysis,
)


def write_results_csv(output_path: Path, rows: list[dict[str, object]]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "operation_name",
        "dataset_size",
        "mean_ms",
        "std_ms",
        "repetitions",
        "operations_per_rep",
    ]

    with open(output_path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def plot_results(
    rows: list[dict[str, object]],
    output_png: Path,
) -> None:
    output_png.parent.mkdir(parents=True, exist_ok=True)

    grouped: dict[str, list[dict[str, object]]] = {}
    for row in rows:
        grouped.setdefault(str(row["operation_name"]), []).append(row)

    for operation_rows in grouped.values():
        operation_rows.sort(key=lambda r: int(r["dataset_size"]))

    plt.figure(figsize=(10, 6))

    for operation_name, operation_rows in grouped.items():
        x = [int(r["dataset_size"]) for r in operation_rows]
        y = [float(r["mean_ms"]) for r in operation_rows]
        plt.loglog(x, y, "o-", label=f"{operation_name} empirical")

    mixed_rows = grouped.get("heap_push_pop_mixed", [])
    if mixed_rows:
        sizes = [int(r["dataset_size"]) for r in mixed_rows]
        anchor_n = int(mixed_rows[0]["dataset_size"])
        anchor_ms = float(mixed_rows[0]["mean_ms"])
        logn_curve = build_theoretical_curve_from_anchor(
            sizes=sizes,
            anchor_n=anchor_n,
            anchor_ms=anchor_ms,
            complexity="O(log n)",
        )
        plt.loglog(sizes, logn_curve, "--", label="O(log n) theoretical")

    plt.xlabel("Dataset size (n)")
    plt.ylabel("Time (ms)")
    plt.title("Empirical Complexity Analysis: Priority Queue with Heap")
    plt.legend()
    plt.grid(True, which="both", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(output_png, dpi=200)
    plt.close()


def main() -> None:
    sizes = [1_000, 10_000, 100_000, 1_000_000, 10_000_000]
    repetitions = 30
    operations_per_rep = 1_000

    print("\n=== RUNNING HEAP COMPLEXITY ANALYSIS ===")
    print(f"Sizes: {sizes}")
    print(f"Repetitions: {repetitions}")
    print(f"Operations per repetition: {operations_per_rep}")

    results = run_heap_complexity_analysis(
        sizes=sizes,
        operations_per_rep=operations_per_rep,
        repetitions=repetitions,
        seed=42,
    )

    rows: list[dict[str, object]] = []
    for result in results:
        row = {
            "operation_name": result.operation_name,
            "dataset_size": result.dataset_size,
            "mean_ms": round(result.mean_ms, 6),
            "std_ms": round(result.std_ms, 6),
            "repetitions": result.repetitions,
            "operations_per_rep": result.operations_per_rep,
        }
        rows.append(row)
        print(row)

    csv_output = PROJECT_ROOT / "reports" / "figures" / "complexity_heap.csv"
    png_output = PROJECT_ROOT / "reports" / "figures" / "complexity_heap.png"

    write_results_csv(csv_output, rows)
    plot_results(rows, png_output)

    print(f"\n[OK] CSV saved to: {csv_output}")
    print(f"[OK] Chart saved to: {png_output}")


if __name__ == "__main__":
    main()