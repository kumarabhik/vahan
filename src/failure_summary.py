"""Aggregate failure patterns by model, category, and condition."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from .failure_explorer import load_failure_frame, resolve_ground_truth_csv, resolve_hyp_csv, resolve_metrics_csv

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "results" / "failure_summary.md"


def _summarize(df: pd.DataFrame, group_columns: list[str]) -> pd.DataFrame:
    summary = (
        df.groupby(group_columns)
        .agg(
            rows=("file", "count"),
            misses=("hit", lambda values: int((~values.astype(bool)).sum())),
            avg_wer=("wer", "mean"),
            avg_hit=("hit", "mean"),
            avg_fuzzy_hit=("fuzzy_hit", "mean"),
            avg_phonetic_hit=("phonetic_hit", "mean"),
        )
        .round(3)
        .reset_index()
    )
    return summary.sort_values(["misses", "avg_wer"], ascending=[False, False]).reset_index(drop=True)


def render_markdown(
    combined_summary: pd.DataFrame,
    by_model_category: pd.DataFrame,
    by_condition_category: pd.DataFrame,
) -> str:
    lines = [
        "# Failure Summary",
        "",
        "## Overall",
        "",
        combined_summary.to_markdown(index=False),
        "",
        "## By Model and Category",
        "",
        by_model_category.to_markdown(index=False) if not by_model_category.empty else "- No scored rows yet.",
        "",
        "## By Condition and Category",
        "",
        by_condition_category.to_markdown(index=False)
        if not by_condition_category.empty
        else "- No scored rows yet.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Aggregate failure patterns from the scored benchmark outputs.")
    parser.add_argument("--ground-truth-csv", default=None, help="Ground-truth manifest path.")
    parser.add_argument("--hyp-csv", default=None, help="Transcript rows CSV path.")
    parser.add_argument("--metrics-csv", default=None, help="Metrics CSV path.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Markdown output path.")
    args = parser.parse_args(argv)

    ground_truth_csv = resolve_ground_truth_csv(args.ground_truth_csv)
    hyp_csv = resolve_hyp_csv(args.hyp_csv)
    metrics_csv = resolve_metrics_csv(args.metrics_csv)
    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = ROOT / output_path

    for required in [ground_truth_csv, hyp_csv, metrics_csv]:
        if not required.exists():
            raise SystemExit(f"Missing required input: {required}")

    df = load_failure_frame(metrics_csv, hyp_csv, ground_truth_csv)
    df = df[df["error"].isna()].dropna(subset=["wer"]).copy()
    if df.empty:
        raise SystemExit("No scored rows are available yet.")

    combined_summary = _summarize(df, ["category"])
    by_model_category = _summarize(df, ["model", "category"])
    by_condition_category = _summarize(df, ["condition", "category"])
    markdown = render_markdown(combined_summary, by_model_category, by_condition_category)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
