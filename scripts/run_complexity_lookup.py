from __future__ import annotations

from pathlib import Path
import csv
import sys

import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from ecommerce_stream.experiments.complexity_lookup import (
    build_theoretical_curve_from_anchor,
    run_lookup_complexity_analysis,
)


def write_results_csv(output_path: Path, rows: list[dict[str, object]]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "structure_name",
        "dataset_size",
        "mean_ms",
        "std_ms",
        "repetitions",
        "lookups_per_rep",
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

    # group rows by structure
    grouped: dict[str, list[dict[str, object]]] = {}
    for row in rows:
        grouped.setdefault(str(row["structure_name"]), []).append(row)

    for structure_rows in grouped.values():
        structure_rows.sort(key=lambda r: int(r["dataset_size"]))

    plt.figure(figsize=(10, 6))

    # empirical curves
    for structure_name, structure_rows in grouped.items():
        x = [int(r["dataset_size"]) for r in structure_rows]
        y = [float(r["mean_ms"]) for r in structure_rows]
        plt.loglog(x, y, "o-", label=f"{structure_name} empirical")

    # O(1) anchored to cuckoo_hash first point
    cuckoo_rows = grouped.get("cuckoo_hash", [])
    if cuckoo_rows:
        sizes = [int(r["dataset_size"]) for r in cuckoo_rows]
        anchor_n = int(cuckoo_rows[0]["dataset_size"])
        anchor_ms = float(cuckoo_rows[0]["mean_ms"])
        o1_curve = build_theoretical_curve_from_anchor(
            sizes=sizes,
            anchor_n=anchor_n,
            anchor_ms=anchor_ms,
            complexity="O(1)",
        )
        plt.loglog(sizes, o1_curve, "--", label="O(1) theoretical")

    # O(n) anchored to linear_scan first point
    linear_rows = grouped.get("linear_scan", [])
    if linear_rows:
        sizes = [int(r["dataset_size"]) for r in linear_rows]
        anchor_n = int(linear_rows[0]["dataset_size"])
        anchor_ms = float(linear_rows[0]["mean_ms"])
        on_curve = build_theoretical_curve_from_anchor(
            sizes=sizes,
            anchor_n=anchor_n,
            anchor_ms=anchor_ms,
            complexity="O(n)",
        )
        plt.loglog(sizes, on_curve, "--", label="O(n) theoretical")

    plt.xlabel("Dataset size (n)")
    plt.ylabel("Time (ms)")
    plt.title("Empirical Complexity Analysis: Exact Lookup")
    plt.legend()
    plt.grid(True, which="both", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(output_png, dpi=200)
    plt.close()


def main() -> None:
    sizes = [1_000, 10_000, 100_000]

    # Important:
    # the brief mentions 100 repetitions; this script is dedicated to that requirement
    repetitions = 100
    lookups_per_rep = 1_000

    print("\n=== RUNNING LOOKUP COMPLEXITY ANALYSIS ===")
    print(f"Sizes: {sizes}")
    print(f"Repetitions: {repetitions}")
    print(f"Lookups per repetition: {lookups_per_rep}")

    results = run_lookup_complexity_analysis(
        sizes=sizes,
        lookups_per_rep=lookups_per_rep,
        repetitions=repetitions,
        seed=42,
    )

    rows: list[dict[str, object]] = []
    for result in results:
        row = {
            "structure_name": result.structure_name,
            "dataset_size": result.dataset_size,
            "mean_ms": round(result.mean_ms, 6),
            "std_ms": round(result.std_ms, 6),
            "repetitions": result.repetitions,
            "lookups_per_rep": result.lookups_per_rep,
        }
        rows.append(row)
        print(row)

    csv_output = PROJECT_ROOT / "reports" / "figures" / "complexity_lookup.csv"
    png_output = PROJECT_ROOT / "reports" / "figures" / "complexity_lookup.png"

    write_results_csv(csv_output, rows)
    plot_results(rows, png_output)

    print(f"\n[OK] CSV saved to: {csv_output}")
    print(f"[OK] Chart saved to: {png_output}")


if __name__ == "__main__":
    main()