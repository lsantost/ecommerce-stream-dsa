from __future__ import annotations

from pathlib import Path
import csv

import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = PROJECT_ROOT / "reports" / "figures"

BENCHMARK_MODE = "final"  # change to: "fast", "final", or "heavy"


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Missing benchmark file: {path}")

    with open(path, "r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        return list(reader)


def group_by_structure(rows: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    grouped: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        structure = row["structure_name"]
        grouped.setdefault(structure, []).append(row)

    for structure_rows in grouped.values():
        structure_rows.sort(key=lambda r: int(r["dataset_size"]))

    return grouped


def plot_line_chart(rows: list[dict[str, str]], x_field: str, y_field: str, title: str, ylabel: str, output_png: Path) -> None:
    grouped = group_by_structure(rows)

    plt.figure(figsize=(10, 6))
    for structure_name, structure_rows in grouped.items():
        x = [int(row[x_field]) for row in structure_rows]
        y = [float(row[y_field]) for row in structure_rows]
        plt.plot(x, y, marker="o", label=structure_name)

    plt.xscale("log")
    plt.yscale("log")
    plt.xlabel("Dataset size")
    plt.ylabel(ylabel)
    plt.title(title)
    plt.legend()
    plt.grid(True, which="both", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(output_png, dpi=200)
    plt.close()


def plot_single_line(rows: list[dict[str, str]], x_field: str, y_field: str, title: str, ylabel: str, output_png: Path) -> None:
    rows.sort(key=lambda r: float(r[x_field]))
    x = [float(row[x_field]) for row in rows]
    y = [float(row[y_field]) for row in rows]

    plt.figure(figsize=(10, 6))
    plt.plot(x, y, marker="o")
    plt.xlabel(x_field.replace("_", " ").title())
    plt.ylabel(ylabel)
    plt.title(title)
    plt.grid(True, which="both", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(output_png, dpi=200)
    plt.close()


def main() -> None:
    try:
        # Base benchmark CSVs
        index_rows = read_csv_rows(REPORTS_DIR / f"benchmark_indexes_{BENCHMARK_MODE}.csv")
        trie_rows = read_csv_rows(REPORTS_DIR / f"benchmark_trie_{BENCHMARK_MODE}.csv")
        bloom_rows = read_csv_rows(REPORTS_DIR / f"benchmark_bloom_{BENCHMARK_MODE}.csv")
        cms_rows = read_csv_rows(REPORTS_DIR / f"benchmark_cms_{BENCHMARK_MODE}.csv")

        # Param sweep CSVs
        bloom_param_rows = read_csv_rows(REPORTS_DIR / f"benchmark_bloom_params_{BENCHMARK_MODE}.csv")
        cms_param_rows = read_csv_rows(REPORTS_DIR / f"benchmark_cms_params_{BENCHMARK_MODE}.csv")

        # ---------------- Base charts ----------------
        plot_line_chart(
            index_rows,
            x_field="dataset_size",
            y_field="mean_ms",
            title=f"Index Benchmark: Exact Lookup Performance ({BENCHMARK_MODE})",
            ylabel="Mean lookup time (ms)",
            output_png=REPORTS_DIR / f"benchmark_indexes_{BENCHMARK_MODE}.png",
        )

        plot_line_chart(
            trie_rows,
            x_field="dataset_size",
            y_field="mean_ms",
            title=f"Autocomplete Benchmark: Trie vs Naive Prefix Scan ({BENCHMARK_MODE})",
            ylabel="Mean query time (ms)",
            output_png=REPORTS_DIR / f"benchmark_trie_{BENCHMARK_MODE}.png",
        )

        bloom_query_rows = [row for row in bloom_rows if row["phase"] == "query"]
        bloom_fp_rows = [row for row in bloom_query_rows if row["structure_name"] == "bloom_filter"]

        plot_line_chart(
            bloom_query_rows,
            x_field="dataset_size",
            y_field="memory_bytes",
            title=f"Bloom Benchmark: Memory Comparison ({BENCHMARK_MODE})",
            ylabel="Memory (bytes)",
            output_png=REPORTS_DIR / f"benchmark_bloom_{BENCHMARK_MODE}_memory.png",
        )

        plot_single_line(
            bloom_fp_rows,
            x_field="dataset_size",
            y_field="false_positive_rate",
            title=f"Bloom Benchmark: False Positive Rate ({BENCHMARK_MODE})",
            ylabel="False positive rate",
            output_png=REPORTS_DIR / f"benchmark_bloom_{BENCHMARK_MODE}_fp.png",
        )

        cms_update_rows = [row for row in cms_rows if row["phase"] == "update"]
        cms_error_rows = [row for row in cms_rows if row["phase"] == "error" and row["structure_name"] == "count_min_sketch"]

        plot_line_chart(
            cms_update_rows,
            x_field="dataset_size",
            y_field="memory_bytes",
            title=f"CMS Benchmark: Memory Comparison ({BENCHMARK_MODE})",
            ylabel="Memory (bytes)",
            output_png=REPORTS_DIR / f"benchmark_cms_{BENCHMARK_MODE}_memory.png",
        )

        plot_single_line(
            cms_error_rows,
            x_field="dataset_size",
            y_field="avg_relative_error",
            title=f"CMS Benchmark: Average Relative Error ({BENCHMARK_MODE})",
            ylabel="Average relative error",
            output_png=REPORTS_DIR / f"benchmark_cms_{BENCHMARK_MODE}_error.png",
        )

        # ---------------- Extra-variable charts ----------------
        plot_single_line(
            bloom_param_rows,
            x_field="false_positive_target",
            y_field="memory_bytes",
            title=f"Bloom Param Sweep: Target FP vs Memory ({BENCHMARK_MODE})",
            ylabel="Memory (bytes)",
            output_png=REPORTS_DIR / f"benchmark_bloom_params_{BENCHMARK_MODE}_memory.png",
        )

        plot_single_line(
            bloom_param_rows,
            x_field="false_positive_target",
            y_field="measured_false_positive_rate",
            title=f"Bloom Param Sweep: Target FP vs Measured FP ({BENCHMARK_MODE})",
            ylabel="Measured false positive rate",
            output_png=REPORTS_DIR / f"benchmark_bloom_params_{BENCHMARK_MODE}_fp.png",
        )

        plot_single_line(
            cms_param_rows,
            x_field="width",
            y_field="memory_bytes",
            title=f"CMS Param Sweep: Width vs Memory ({BENCHMARK_MODE})",
            ylabel="Memory (bytes)",
            output_png=REPORTS_DIR / f"benchmark_cms_params_{BENCHMARK_MODE}_memory.png",
        )

        plot_single_line(
            cms_param_rows,
            x_field="width",
            y_field="avg_relative_error",
            title=f"CMS Param Sweep: Width vs Relative Error ({BENCHMARK_MODE})",
            ylabel="Average relative error",
            output_png=REPORTS_DIR / f"benchmark_cms_params_{BENCHMARK_MODE}_error.png",
        )

        print(f"[OK] Charts saved in: {REPORTS_DIR}")

    except FileNotFoundError as exc:
        print(f"[ERROR] {exc}")


if __name__ == "__main__":
    main()