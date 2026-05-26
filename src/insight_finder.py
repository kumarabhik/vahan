"""Extract concise benchmark insights from measured outputs."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from .recommend import choose_default_model, choose_fallback_model, summarize_models

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_METRICS_CSV = ROOT / "results" / "metrics.csv"
DEFAULT_OUTPUT = ROOT / "results" / "insights.md"


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _top_table(df: pd.DataFrame, group_column: str, metric: str, ascending: bool) -> pd.DataFrame:
    grouped = (
        df.groupby(group_column)
        .agg(rows=("file", "count"), wer=("wer", "mean"), hit=("hit", "mean"), latency_ms=("latency_ms", "mean"))
        .round(3)
        .reset_index()
    )
    if grouped.empty:
        return grouped
    return grouped.sort_values(metric, ascending=ascending).reset_index(drop=True)


def render_markdown(metrics_csv: Path, scored: pd.DataFrame) -> str:
    summary = summarize_models(scored).round(3)
    default_model = choose_default_model(summary)
    fallback_model = choose_fallback_model(summary, default_model)
    best_wer_model = summary.sort_values(["wer", "hit", "avg_latency_ms"], ascending=[True, False, True]).iloc[0]
    fastest_model = summary.sort_values(["avg_latency_ms", "hit", "wer"], ascending=[True, False, True]).iloc[0]
    condition_table = _top_table(scored, "condition", "hit", ascending=False)
    language_table = _top_table(scored, "language", "hit", ascending=False)

    locality_rows = scored.dropna(subset=["locality"]).copy()
    locality_rows["locality"] = locality_rows["locality"].astype(str).str.strip()
    locality_rows = locality_rows[locality_rows["locality"] != ""]
    hardest_localities = _top_table(locality_rows, "locality", "hit", ascending=True).head(5)

    lines = [
        "# Benchmark Insights",
        "",
        f"- Source metrics: `{_display_path(metrics_csv)}`",
        f"- Scored rows: {len(scored)}",
        f"- Models present: {', '.join(summary['model'].astype(str))}",
        "",
        "## Headline Bullets",
        "",
        f"- Current default recommendation is `{default_model['model']}` because it leads on locality hit ({default_model['hit']:.3f}) with WER {default_model['wer']:.3f}.",
        f"- Fastest acceptable fallback is `{fallback_model['model']}` at {fallback_model['avg_latency_ms']:.1f} ms.",
        f"- Best raw WER is `{best_wer_model['model']}` at {best_wer_model['wer']:.3f}.",
        f"- Lowest latency is `{fastest_model['model']}` at {fastest_model['avg_latency_ms']:.1f} ms.",
        "",
        "## Per-model Summary",
        "",
        summary.to_markdown(index=False),
        "",
        "## Condition Ranking",
        "",
    ]

    if condition_table.empty:
        lines.append("- No condition data available yet.")
    else:
        easiest = condition_table.iloc[0]
        hardest = condition_table.sort_values(["hit", "wer"], ascending=[True, False]).iloc[0]
        lines.append(condition_table.to_markdown(index=False))
        lines.extend(
            [
                "",
                f"- Easiest current condition: `{easiest['condition']}` with hit {easiest['hit']:.3f}.",
                f"- Hardest current condition: `{hardest['condition']}` with hit {hardest['hit']:.3f}.",
            ]
        )

    lines.extend(["", "## Language Ranking", ""])
    if language_table.empty:
        lines.append("- No language data available yet.")
    else:
        lines.append(language_table.to_markdown(index=False))

    lines.extend(["", "## Hardest Localities", ""])
    if hardest_localities.empty:
        lines.append("- No populated locality labels are available yet.")
    else:
        lines.append(hardest_localities.to_markdown(index=False))

    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract concise benchmark insights from metrics.")
    parser.add_argument("--metrics-csv", default=str(DEFAULT_METRICS_CSV), help="Metrics CSV path.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Markdown output path.")
    args = parser.parse_args(argv)

    metrics_csv = Path(args.metrics_csv)
    output_path = Path(args.output)
    if not metrics_csv.is_absolute():
        metrics_csv = ROOT / metrics_csv
    if not output_path.is_absolute():
        output_path = ROOT / output_path

    if not metrics_csv.exists():
        raise SystemExit(f"Missing metrics CSV: {metrics_csv}")

    scored = pd.read_csv(metrics_csv).dropna(subset=["wer"]).copy()
    if scored.empty:
        raise SystemExit("metrics.csv has no scored rows to summarize.")

    markdown = render_markdown(metrics_csv, scored)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
