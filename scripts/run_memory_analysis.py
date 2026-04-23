from __future__ import annotations

from pathlib import Path
import csv
import sys

import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from ecommerce_stream.experiments.memory_analysis import run_memory_analysis


def write_results_csv(output_path: Path, rows: list[dict[str, object]]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "structure_name",
        "dataset_size",
        "scenario",
        "current_bytes",
        "peak_bytes",
    ]

    with open(output_path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def plot_bloom_vs_set(rows: list[dict[str, object]], output_png: Path) -> None:
    output_png.parent.mkdir(parents=True, exist_ok=True)

    filtered = [row for row in rows if row["scenario"] == "membership"]

    grouped: dict[str, list[dict[str, object]]] = {}
    for row in filtered:
        grouped.setdefault(str(row["structure_name"]), []).append(row)

    for structure_rows in grouped.values():
        structure_rows.sort(key=lambda r: int(r["dataset_size"]))

    plt.figure(figsize=(10, 6))

    for structure_name, structure_rows in grouped.items():
        x = [int(r["dataset_size"]) for r in structure_rows]
        y = [int(r["peak_bytes"]) for r in structure_rows]
        plt.plot(x, y, marker="o", label=structure_name)

    plt.xscale("log")
    plt.yscale("log")
    plt.xlabel("Dataset size (n)")
    plt.ylabel("Peak memory (bytes)")
    plt.title("Memory Analysis: Bloom Filter vs Python Set")
    plt.legend()
    plt.grid(True, which="both", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(output_png, dpi=200)
    plt.close()


def plot_cms_vs_dict(rows: list[dict[str, object]], output_png: Path) -> None:
    output_png.parent.mkdir(parents=True, exist_ok=True)

    filtered = [row for row in rows if row["scenario"] == "frequency_counting"]

    grouped: dict[str, list[dict[str, object]]] = {}
    for row in filtered:
        grouped.setdefault(str(row["structure_name"]), []).append(row)

    for structure_rows in grouped.values():
        structure_rows.sort(key=lambda r: int(r["dataset_size"]))

    plt.figure(figsize=(10, 6))

    for structure_name, structure_rows in grouped.items():
        x = [int(r["dataset_size"]) for r in structure_rows]
        y = [int(r["peak_bytes"]) for r in structure_rows]
        plt.plot(x, y, marker="o", label=structure_name)

    plt.xscale("log")
    plt.yscale("log")
    plt.xlabel("Dataset size (n)")
    plt.ylabel("Peak memory (bytes)")
    plt.title("Memory Analysis: Count-Min Sketch vs Python Dict")
    plt.legend()
    plt.grid(True, which="both", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(output_png, dpi=200)
    plt.close()


def main() -> None:
    # Estrategia final recomendada:
    # - general memory analysis hasta 100K
    # - Bloom/CMS sí escalan hasta 1M
    general_sizes = [1_000, 10_000, 100_000]
    extended_sizes = [1_000, 10_000, 100_000, 1_000_000]

    print("\n=== RUNNING MEMORY ANALYSIS ===")
    print(f"General sizes (exact structures): {general_sizes}")
    print(f"Extended sizes (Bloom/CMS): {extended_sizes}")

    results = run_memory_analysis(
        general_sizes=general_sizes,
        extended_sizes=extended_sizes,
        bloom_false_positive_rate=0.01,
        cms_distinct_keys=1000,
        cms_width=2000,
        cms_depth=5,
        seed=42,
    )

    rows: list[dict[str, object]] = []
    for result in results:
        row = {
            "structure_name": result.structure_name,
            "dataset_size": result.dataset_size,
            "scenario": result.scenario,
            "current_bytes": result.current_bytes,
            "peak_bytes": result.peak_bytes,
        }
        rows.append(row)
        print(row)

    csv_output = PROJECT_ROOT / "reports" / "figures" / "memory_analysis.csv"
    bloom_png = PROJECT_ROOT / "reports" / "figures" / "memory_bloom_vs_set.png"
    cms_png = PROJECT_ROOT / "reports" / "figures" / "memory_cms_vs_dict.png"

    write_results_csv(csv_output, rows)
    plot_bloom_vs_set(rows, bloom_png)
    plot_cms_vs_dict(rows, cms_png)

    print(f"\n[OK] CSV saved to: {csv_output}")
    print(f"[OK] Bloom memory chart saved to: {bloom_png}")
    print(f"[OK] CMS memory chart saved to: {cms_png}")


if __name__ == "__main__":
    main()