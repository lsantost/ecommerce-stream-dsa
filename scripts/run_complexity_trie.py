from __future__ import annotations

from pathlib import Path
import csv
import sys

import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from ecommerce_stream.experiments.complexity_trie import (
    build_theoretical_curve_from_anchor,
    run_trie_complexity_analysis,
)


def write_results_csv(output_path: Path, rows: list[dict[str, object]]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "structure_name",
        "dataset_size",
        "mean_ms",
        "std_ms",
        "repetitions",
        "queries_per_rep",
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
        grouped.setdefault(str(row["structure_name"]), []).append(row)

    for structure_rows in grouped.values():
        structure_rows.sort(key=lambda r: int(r["dataset_size"]))

    plt.figure(figsize=(10, 6))

    for structure_name, structure_rows in grouped.items():
        x = [int(r["dataset_size"]) for r in structure_rows]
        y = [float(r["mean_ms"]) for r in structure_rows]
        plt.loglog(x, y, "o-", label=f"{structure_name} empirical")

    # O(1)-like reference anchored to trie first point
    trie_rows = grouped.get("trie", [])
    if trie_rows:
        sizes = [int(r["dataset_size"]) for r in trie_rows]
        anchor_n = int(trie_rows[0]["dataset_size"])
        anchor_ms = float(trie_rows[0]["mean_ms"])
        o1_curve = build_theoretical_curve_from_anchor(
            sizes=sizes,
            anchor_n=anchor_n,
            anchor_ms=anchor_ms,
            complexity="O(1)",
        )
        plt.loglog(sizes, o1_curve, "--", label="slow-growth reference")

    # O(n) reference anchored to naive scan first point
    scan_rows = grouped.get("naive_prefix_scan", [])
    if scan_rows:
        sizes = [int(r["dataset_size"]) for r in scan_rows]
        anchor_n = int(scan_rows[0]["dataset_size"])
        anchor_ms = float(scan_rows[0]["mean_ms"])
        on_curve = build_theoretical_curve_from_anchor(
            sizes=sizes,
            anchor_n=anchor_n,
            anchor_ms=anchor_ms,
            complexity="O(n)",
        )
        plt.loglog(sizes, on_curve, "--", label="O(n) theoretical")

    plt.xlabel("Dataset size (n)")
    plt.ylabel("Time (ms)")
    plt.title("Empirical Complexity Analysis: Autocomplete Prefix Search")
    plt.legend()
    plt.grid(True, which="both", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(output_png, dpi=200)
    plt.close()


def main() -> None:
    '''sizes = [1_000, 10_000, 100_000]
    repetitions = 100
    queries_per_rep = 200'''

    sizes = [1_000, 5_000, 10_000]
    repetitions = 100
    queries_per_rep = 200

    print("\n=== RUNNING TRIE COMPLEXITY ANALYSIS ===")
    print(f"Sizes: {sizes}")
    print(f"Repetitions: {repetitions}")
    print(f"Queries per repetition: {queries_per_rep}")

    results = run_trie_complexity_analysis(
        sizes=sizes,
        queries_per_rep=queries_per_rep,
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
            "queries_per_rep": result.queries_per_rep,
        }
        rows.append(row)
        print(row)

    csv_output = PROJECT_ROOT / "reports" / "figures" / "complexity_trie.csv"
    png_output = PROJECT_ROOT / "reports" / "figures" / "complexity_trie.png"

    write_results_csv(csv_output, rows)
    plot_results(rows, png_output)

    print(f"\n[OK] CSV saved to: {csv_output}")
    print(f"[OK] Chart saved to: {png_output}")


if __name__ == "__main__":
    main()