from __future__ import annotations

from pathlib import Path
import csv

import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = PROJECT_ROOT / "reports" / "figures"

BENCHMARK_MODE = "heavy"  # change to: "fast", "final", or "heavy"


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Missing benchmark file: {path}")

    with open(path, "r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        return list(reader)


def group_by_structure(rows: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    grouped: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        grouped.setdefault(row["structure_name"], []).append(row)

    for structure_rows in grouped.values():
        structure_rows.sort(key=lambda r: int(r["dataset_size"]))

    return grouped


def plot_line_chart(
    rows: list[dict[str, str]],
    x_field: str,
    y_field: str,
    title: str,
    ylabel: str,
    output_png: Path,
    log_x: bool = True,
    log_y: bool = True,
) -> None:
    grouped = group_by_structure(rows)

    plt.figure(figsize=(10, 6))
    for structure_name, structure_rows in grouped.items():
        x = [int(row[x_field]) for row in structure_rows]
        y = [float(row[y_field]) for row in structure_rows]
        plt.plot(x, y, marker="o", label=structure_name)

    if log_x:
        plt.xscale("log")
    if log_y:
        plt.yscale("log")

    plt.xlabel("Dataset size")
    plt.ylabel(ylabel)
    plt.title(title)
    plt.legend()
    plt.grid(True, which="both", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(output_png, dpi=200)
    plt.close()


def plot_single_line(
    rows: list[dict[str, str]],
    x_field: str,
    y_field: str,
    title: str,
    ylabel: str,
    output_png: Path,
    log_x: bool = False,
    log_y: bool = False,
) -> None:
    sorted_rows = sorted(rows, key=lambda r: float(r[x_field]))
    x = [float(row[x_field]) for row in sorted_rows]
    y = [float(row[y_field]) for row in sorted_rows]

    plt.figure(figsize=(10, 6))
    plt.plot(x, y, marker="o")

    if log_x:
        plt.xscale("log")
    if log_y:
        plt.yscale("log")

    plt.xlabel(x_field.replace("_", " ").title())
    plt.ylabel(ylabel)
    plt.title(title)
    plt.grid(True, which="both", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(output_png, dpi=200)
    plt.close()


def plot_bar_latest(
    rows: list[dict[str, str]],
    y_field: str,
    title_prefix: str,
    ylabel: str,
    output_png: Path,
) -> None:
    max_size = max(int(row["dataset_size"]) for row in rows)
    latest_rows = [row for row in rows if int(row["dataset_size"]) == max_size]
    latest_rows.sort(key=lambda r: float(r[y_field]))

    names = [row["structure_name"] for row in latest_rows]
    values = [float(row[y_field]) for row in latest_rows]

    plt.figure(figsize=(9, 5))
    plt.bar(names, values)
    plt.xlabel("Structure")
    plt.ylabel(ylabel)
    plt.title(f"{title_prefix} ({max_size:,}) - {BENCHMARK_MODE}")
    plt.tight_layout()
    plt.savefig(output_png, dpi=200)
    plt.close()


def save_index_charts(rows: list[dict[str, str]]) -> None:
    plot_line_chart(
        rows,
        x_field="dataset_size",
        y_field="mean_ms",
        title=f"Index Benchmark: Exact Lookup Performance ({BENCHMARK_MODE})",
        ylabel="Mean lookup time (ms)",
        output_png=REPORTS_DIR / f"benchmark_indexes_{BENCHMARK_MODE}.png",
    )

    plot_bar_latest(
        rows,
        y_field="mean_ms",
        title_prefix="Index Benchmark at Largest Dataset Size",
        ylabel="Mean lookup time (ms)",
        output_png=REPORTS_DIR / f"benchmark_indexes_{BENCHMARK_MODE}_bar.png",
    )


def save_trie_charts(rows: list[dict[str, str]]) -> None:
    plot_line_chart(
        rows,
        x_field="dataset_size",
        y_field="mean_ms",
        title=f"Autocomplete Benchmark: Trie vs Naive Prefix Scan ({BENCHMARK_MODE})",
        ylabel="Mean query time (ms)",
        output_png=REPORTS_DIR / f"benchmark_trie_{BENCHMARK_MODE}.png",
    )

    plot_bar_latest(
        rows,
        y_field="mean_ms",
        title_prefix="Trie Benchmark at Largest Dataset Size",
        ylabel="Mean query time (ms)",
        output_png=REPORTS_DIR / f"benchmark_trie_{BENCHMARK_MODE}_bar.png",
    )


def save_bloom_charts(rows: list[dict[str, str]]) -> None:
    query_rows = [row for row in rows if row["phase"] == "query"]
    insert_rows = [row for row in rows if row["phase"] == "insert"]
    bloom_fp_rows = [
        row for row in query_rows
        if row["structure_name"] == "bloom_filter"
    ]

    plot_line_chart(
        query_rows,
        x_field="dataset_size",
        y_field="mean_ms",
        title=f"Bloom Benchmark: Query Time Comparison ({BENCHMARK_MODE})",
        ylabel="Mean query time (ms)",
        output_png=REPORTS_DIR / f"benchmark_bloom_{BENCHMARK_MODE}_query.png",
    )

    plot_line_chart(
        insert_rows,
        x_field="dataset_size",
        y_field="mean_ms",
        title=f"Bloom Benchmark: Insert Time Comparison ({BENCHMARK_MODE})",
        ylabel="Mean insert time (ms)",
        output_png=REPORTS_DIR / f"benchmark_bloom_{BENCHMARK_MODE}_insert.png",
    )

    plot_line_chart(
        query_rows,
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
        title=f"Bloom Benchmark: Measured False Positive Rate ({BENCHMARK_MODE})",
        ylabel="False positive rate",
        output_png=REPORTS_DIR / f"benchmark_bloom_{BENCHMARK_MODE}_fp.png",
        log_x=True,
        log_y=False,
    )


def save_cms_charts(rows: list[dict[str, str]]) -> None:
    update_rows = [row for row in rows if row["phase"] == "update"]
    error_rows = [
        row for row in rows
        if row["phase"] == "error" and row["structure_name"] == "count_min_sketch"
    ]

    plot_line_chart(
        update_rows,
        x_field="dataset_size",
        y_field="mean_ms",
        title=f"CMS Benchmark: Update Time Comparison ({BENCHMARK_MODE})",
        ylabel="Mean update time (ms)",
        output_png=REPORTS_DIR / f"benchmark_cms_{BENCHMARK_MODE}_update.png",
    )

    plot_line_chart(
        update_rows,
        x_field="dataset_size",
        y_field="memory_bytes",
        title=f"CMS Benchmark: Memory Comparison ({BENCHMARK_MODE})",
        ylabel="Memory (bytes)",
        output_png=REPORTS_DIR / f"benchmark_cms_{BENCHMARK_MODE}_memory.png",
    )

    plot_single_line(
        error_rows,
        x_field="dataset_size",
        y_field="avg_relative_error",
        title=f"CMS Benchmark: Average Relative Error ({BENCHMARK_MODE})",
        ylabel="Average relative error",
        output_png=REPORTS_DIR / f"benchmark_cms_{BENCHMARK_MODE}_error.png",
        log_x=True,
        log_y=False,
    )


def save_bloom_param_charts(rows: list[dict[str, str]]) -> None:
    plot_single_line(
        rows,
        x_field="false_positive_target",
        y_field="memory_bytes",
        title=f"Bloom Param Sweep: Target FP vs Memory ({BENCHMARK_MODE})",
        ylabel="Memory (bytes)",
        output_png=REPORTS_DIR / f"benchmark_bloom_params_{BENCHMARK_MODE}_memory.png",
        log_x=True,
        log_y=True,
    )

    plot_single_line(
        rows,
        x_field="false_positive_target",
        y_field="measured_false_positive_rate",
        title=f"Bloom Param Sweep: Target FP vs Measured FP ({BENCHMARK_MODE})",
        ylabel="Measured false positive rate",
        output_png=REPORTS_DIR / f"benchmark_bloom_params_{BENCHMARK_MODE}_fp.png",
        log_x=True,
        log_y=False,
    )


def save_cms_param_charts(rows: list[dict[str, str]]) -> None:
    plot_single_line(
        rows,
        x_field="width",
        y_field="memory_bytes",
        title=f"CMS Param Sweep: Width vs Memory ({BENCHMARK_MODE})",
        ylabel="Memory (bytes)",
        output_png=REPORTS_DIR / f"benchmark_cms_params_{BENCHMARK_MODE}_memory.png",
        log_x=True,
        log_y=True,
    )

    plot_single_line(
        rows,
        x_field="width",
        y_field="avg_relative_error",
        title=f"CMS Param Sweep: Width vs Relative Error ({BENCHMARK_MODE})",
        ylabel="Average relative error",
        output_png=REPORTS_DIR / f"benchmark_cms_params_{BENCHMARK_MODE}_error.png",
        log_x=True,
        log_y=False,
    )


def main() -> None:
    try:
        index_rows = read_csv_rows(REPORTS_DIR / f"benchmark_indexes_{BENCHMARK_MODE}.csv")
        trie_rows = read_csv_rows(REPORTS_DIR / f"benchmark_trie_{BENCHMARK_MODE}.csv")
        bloom_rows = read_csv_rows(REPORTS_DIR / f"benchmark_bloom_{BENCHMARK_MODE}.csv")
        cms_rows = read_csv_rows(REPORTS_DIR / f"benchmark_cms_{BENCHMARK_MODE}.csv")

        bloom_param_rows = read_csv_rows(REPORTS_DIR / f"benchmark_bloom_params_{BENCHMARK_MODE}.csv")
        cms_param_rows = read_csv_rows(REPORTS_DIR / f"benchmark_cms_params_{BENCHMARK_MODE}.csv")

        save_index_charts(index_rows)
        print("[OK] Index charts created")

        save_trie_charts(trie_rows)
        print("[OK] Trie charts created")

        save_bloom_charts(bloom_rows)
        print("[OK] Bloom charts created")

        save_cms_charts(cms_rows)
        print("[OK] CMS charts created")

        save_bloom_param_charts(bloom_param_rows)
        print("[OK] Bloom parameter charts created")

        save_cms_param_charts(cms_param_rows)
        print("[OK] CMS parameter charts created")

        print(f"\n[OK] Charts saved in: {REPORTS_DIR}")

    except FileNotFoundError as exc:
        print(f"[ERROR] {exc}")


if __name__ == "__main__":
    main()