from __future__ import annotations

from pathlib import Path
import csv

import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = PROJECT_ROOT / "reports" / "figures"

BENCHMARK_MODE = "heavy"  # change if needed


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path}")

    with open(path, "r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        return list(reader)


def build_bloom_tradeoff_rows() -> list[dict[str, object]]:
    benchmark_rows = read_csv_rows(REPORTS_DIR / f"benchmark_bloom_{BENCHMARK_MODE}.csv")
    memory_rows = read_csv_rows(REPORTS_DIR / "memory_analysis.csv")

    # benchmark: query phase only
    benchmark_rows = [
        row for row in benchmark_rows
        if row["phase"] == "query"
    ]

    # memory: membership scenario only
    memory_rows = [
        row for row in memory_rows
        if row["scenario"] == "membership"
    ]

    merged: list[dict[str, object]] = []

    for b in benchmark_rows:
        for m in memory_rows:
            if (
                b["structure_name"] == m["structure_name"]
                and int(b["dataset_size"]) == int(m["dataset_size"])
            ):
                merged.append(
                    {
                        "structure_name": b["structure_name"],
                        "dataset_size": int(b["dataset_size"]),
                        "time_ms": float(b["mean_ms"]),
                        "peak_bytes": int(m["peak_bytes"]),
                    }
                )
                break

    return merged


def build_cms_tradeoff_rows() -> list[dict[str, object]]:
    benchmark_rows = read_csv_rows(REPORTS_DIR / f"benchmark_cms_{BENCHMARK_MODE}.csv")
    memory_rows = read_csv_rows(REPORTS_DIR / "memory_analysis.csv")

    # benchmark: update phase only
    benchmark_rows = [
        row for row in benchmark_rows
        if row["phase"] == "update"
    ]

    # memory: frequency counting scenario only
    memory_rows = [
        row for row in memory_rows
        if row["scenario"] == "frequency_counting"
    ]

    merged: list[dict[str, object]] = []

    for b in benchmark_rows:
        for m in memory_rows:
            if (
                b["structure_name"] == m["structure_name"]
                and int(b["dataset_size"]) == int(m["dataset_size"])
            ):
                merged.append(
                    {
                        "structure_name": b["structure_name"],
                        "dataset_size": int(b["dataset_size"]),
                        "time_ms": float(b["mean_ms"]),
                        "peak_bytes": int(m["peak_bytes"]),
                    }
                )
                break

    return merged


def plot_tradeoff_scatter(
    rows: list[dict[str, object]],
    title: str,
    ylabel: str,
    output_png: Path,
) -> None:
    output_png.parent.mkdir(parents=True, exist_ok=True)

    plt.figure(figsize=(10, 6))

    grouped: dict[str, list[dict[str, object]]] = {}
    for row in rows:
        grouped.setdefault(str(row["structure_name"]), []).append(row)

    for structure_name, structure_rows in grouped.items():
        structure_rows.sort(key=lambda r: int(r["dataset_size"]))

        x = [float(r["peak_bytes"]) for r in structure_rows]
        y = [float(r["time_ms"]) for r in structure_rows]

        plt.scatter(x, y, label=structure_name, s=80)

        for r in structure_rows:
            plt.annotate(
                f"{int(r['dataset_size']):,}",
                (float(r["peak_bytes"]), float(r["time_ms"])),
                textcoords="offset points",
                xytext=(5, 5),
                fontsize=8,
            )

    plt.xscale("log")
    plt.yscale("log")
    plt.xlabel("Peak memory (bytes)")
    plt.ylabel(ylabel)
    plt.title(title)
    plt.legend()
    plt.grid(True, which="both", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(output_png, dpi=200)
    plt.close()


def main() -> None:
    try:
        bloom_rows = build_bloom_tradeoff_rows()
        cms_rows = build_cms_tradeoff_rows()

        bloom_output = REPORTS_DIR / f"tradeoff_bloom_{BENCHMARK_MODE}.png"
        cms_output = REPORTS_DIR / f"tradeoff_cms_{BENCHMARK_MODE}.png"

        plot_tradeoff_scatter(
            rows=bloom_rows,
            title=f"Trade-off Scatter: Bloom Filter vs Python Set ({BENCHMARK_MODE})",
            ylabel="Mean query time (ms)",
            output_png=bloom_output,
        )

        plot_tradeoff_scatter(
            rows=cms_rows,
            title=f"Trade-off Scatter: CMS vs Python Dict ({BENCHMARK_MODE})",
            ylabel="Mean update time (ms)",
            output_png=cms_output,
        )

        print(f"[OK] Bloom trade-off scatter saved to: {bloom_output}")
        print(f"[OK] CMS trade-off scatter saved to: {cms_output}")

    except FileNotFoundError as exc:
        print(f"[ERROR] {exc}")


if __name__ == "__main__":
    main()