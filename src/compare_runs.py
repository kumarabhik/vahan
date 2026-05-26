"""Compare two metrics bundles or benchmark runs."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from .recommend import summarize_models

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LEFT = ROOT / "results" / "metrics.csv"
DEFAULT_RIGHT = ROOT / "results" / "external_hi" / "metrics.csv"
DEFAULT_OUTPUT = ROOT / "results" / "compare_runs.md"
COMPARISON_COLUMNS = ["wer", "cer", "hit", "fuzzy_hit", "phonetic_hit", "avg_latency_ms"]


def load_summary(metrics_csv: Path) -> pd.DataFrame:
    df = pd.read_csv(metrics_csv).dropna(subset=["wer"]).copy()
    if df.empty:
        raise SystemExit(f"{metrics_csv} has no scored rows to compare.")
    return summarize_models(df).round(3)


def build_delta_table(left: pd.DataFrame, right: pd.DataFrame) -> pd.DataFrame:
    merged = left.merge(right, on="model", suffixes=("_left", "_right"))
    if merged.empty:
        return pd.DataFrame(columns=["model", "metric", "left", "right", "delta_right_minus_left"])

    rows: list[dict[str, object]] = []
    for _, row in merged.iterrows():
        for column in COMPARISON_COLUMNS:
            left_value = float(row[f"{column}_left"])
            right_value = float(row[f"{column}_right"])
            rows.append(
                {
                    "model": row["model"],
                    "metric": column,
                    "left": round(left_value, 3),
                    "right": round(right_value, 3),
                    "delta_right_minus_left": round(right_value - left_value, 3),
                }
            )
    return pd.DataFrame(rows)


def render_markdown(
    left_summary: pd.DataFrame,
    right_summary: pd.DataFrame,
    delta_table: pd.DataFrame,
    left_label: str,
    right_label: str,
) -> str:
    lines = [
        "# Run Comparison",
        "",
        f"- Left run: `{left_label}`",
        f"- Right run: `{right_label}`",
        "",
        f"## {left_label}",
        "",
        left_summary.to_markdown(index=False),
        "",
        f"## {right_label}",
        "",
        right_summary.to_markdown(index=False),
        "",
        "## Shared Model Deltas",
        "",
    ]
    if delta_table.empty:
        lines.append("- No overlapping model names were found between the two runs.")
    else:
        lines.append(delta_table.to_markdown(index=False))
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare two metrics bundles.")
    parser.add_argument("--left-metrics-csv", default=str(DEFAULT_LEFT), help="Left metrics CSV path.")
    parser.add_argument("--right-metrics-csv", default=str(DEFAULT_RIGHT), help="Right metrics CSV path.")
    parser.add_argument("--left-label", default="left", help="Label for the left run.")
    parser.add_argument("--right-label", default="right", help="Label for the right run.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Markdown output path.")
    args = parser.parse_args(argv)

    left_metrics_csv = Path(args.left_metrics_csv)
    right_metrics_csv = Path(args.right_metrics_csv)
    output_path = Path(args.output)
    if not left_metrics_csv.is_absolute():
        left_metrics_csv = ROOT / left_metrics_csv
    if not right_metrics_csv.is_absolute():
        right_metrics_csv = ROOT / right_metrics_csv
    if not output_path.is_absolute():
        output_path = ROOT / output_path

    for required in [left_metrics_csv, right_metrics_csv]:
        if not required.exists():
            raise SystemExit(f"Missing required input: {required}")

    left_summary = load_summary(left_metrics_csv)
    right_summary = load_summary(right_metrics_csv)
    delta_table = build_delta_table(left_summary, right_summary)
    markdown = render_markdown(
        left_summary,
        right_summary,
        delta_table,
        args.left_label,
        args.right_label,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
