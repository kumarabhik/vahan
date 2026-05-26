"""Draft result-aware notes for the 10-slide walkthrough."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from .report_context import (
    DEFAULT_GT_CSV,
    DEFAULT_HYP_CSV,
    DEFAULT_METRICS_CSV,
    prepare_context,
)

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "results" / "walkthrough_notes.md"
DEFAULT_CHARTS_DIR = ROOT / "charts"


def _chart_label(charts_dir: Path, file_name: str) -> str:
    chart_path = charts_dir / file_name
    return f"`charts/{file_name}`" if chart_path.exists() else f"`charts/{file_name}` (not generated yet)"


def render_markdown(context: dict[str, object], charts_dir: Path) -> str:
    summary = context["summary"]
    per_condition = context["per_condition"]
    hardest_localities = context["hardest_localities"]
    examples = context["examples"]
    default_model = context["default_model"]
    fallback_model = context["fallback_model"]
    notes = context["notes"]
    scored = context["scored"]

    best_wer_row = summary.sort_values(["wer", "hit"], ascending=[True, False]).iloc[0]
    easiest_condition = per_condition.sort_values(["hit", "wer"], ascending=[False, True]).iloc[0]
    hardest_condition = per_condition.sort_values(["hit", "wer"], ascending=[True, False]).iloc[0]

    lines = [
        "# Walkthrough Notes",
        "",
        "## Slide 1 - Problem",
        f"- Benchmark the narrow business task: extracting Bangalore locality names reliably from messy spoken Hindi, Hinglish, and Kannada.",
        "",
        "## Slide 2 - Dataset",
        f"- Current scored rows: {len(scored)}.",
        f"- Conditions currently represented: {', '.join(context['conditions']) if context['conditions'] else 'none'}.",
        f"- Languages currently represented: {', '.join(context['languages']) if context['languages'] else 'none'}.",
        "",
        "## Slide 3 - Models",
        f"- Models currently present: {', '.join(summary['model'].astype(str))}.",
        "",
        "## Slide 4 - Metrics",
        "- Keep the framing business-first: locality hit is the headline metric, with WER, latency, and cost as supporting evidence.",
        "",
        "## Slide 5 - Headline Accuracy",
        f"- Chart: {_chart_label(charts_dir, 'wer_by_model.png')}",
        f"- Lowest current WER: `{best_wer_row['model']}` at {best_wer_row['wer']:.3f}.",
        "",
        "## Slide 6 - Business Metric",
        f"- Chart: {_chart_label(charts_dir, 'locality_hit_by_model.png')}",
        f"- Best current locality hit model: `{default_model['model']}` at {default_model['hit']:.3f}.",
        "",
        "## Slide 7 - Failure Analysis",
    ]

    if examples.empty:
        lines.append("- No joined failure examples are available yet.")
    else:
        for _, row in examples.head(2).iterrows():
            locality = "unknown locality" if pd.isna(row.get("locality")) or not str(row.get("locality")).strip() else str(row.get("locality"))
            lines.append(
                f"- `{row['model']}` on `{row['file']}` ({row['condition']}) missed `{locality}` with WER {row['wer']:.3f}."
            )

    lines.extend(["", "## Slide 8 - Surprising Insight"])
    if not hardest_localities.empty:
        hardest = hardest_localities.iloc[0]
        lines.append(
            f"- Hardest locality so far: `{hardest['locality']}` with average hit {hardest['hit']:.3f}."
        )
    elif len(per_condition) == 1:
        lines.append("- Only one condition is scored so far, so the surprise insight should wait for the self-recorded run.")
    else:
        lines.append(
            f"- Biggest current spread is by condition: easiest is `{easiest_condition['condition']}` and hardest is `{hardest_condition['condition']}`."
        )

    lines.extend(
        [
            "",
            "## Slide 9 - Recommendation",
            f"- Default: `{default_model['model']}`.",
            f"- Fallback when latency matters more: `{fallback_model['model']}`.",
            "",
            "## Slide 10 - Limitations and Next Step",
        ]
    )
    if notes:
        lines.extend(f"- {note}" for note in notes)
    lines.extend(
        [
            "- Replace this draft with the self-recorded 30-file benchmark before the final walkthrough.",
            f"- Generate the companion charts with {_chart_label(charts_dir, 'wer_by_condition.png')} and {_chart_label(charts_dir, 'latency_by_model.png')}.",
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Draft result-aware notes for the final walkthrough.")
    parser.add_argument("--metrics-csv", default=str(DEFAULT_METRICS_CSV), help="Metrics CSV path.")
    parser.add_argument("--hyp-csv", default=str(DEFAULT_HYP_CSV), help="Transcript CSV path.")
    parser.add_argument("--ground-truth-csv", default=str(DEFAULT_GT_CSV), help="Ground-truth manifest path.")
    parser.add_argument("--charts-dir", default=str(DEFAULT_CHARTS_DIR), help="Charts directory.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Markdown output path.")
    args = parser.parse_args(argv)

    metrics_csv = ROOT / args.metrics_csv if not Path(args.metrics_csv).is_absolute() else Path(args.metrics_csv)
    hyp_csv = ROOT / args.hyp_csv if not Path(args.hyp_csv).is_absolute() else Path(args.hyp_csv)
    ground_truth_csv = (
        ROOT / args.ground_truth_csv if not Path(args.ground_truth_csv).is_absolute() else Path(args.ground_truth_csv)
    )
    charts_dir = ROOT / args.charts_dir if not Path(args.charts_dir).is_absolute() else Path(args.charts_dir)
    output_path = ROOT / args.output if not Path(args.output).is_absolute() else Path(args.output)

    for required in [metrics_csv, hyp_csv, ground_truth_csv]:
        if not required.exists():
            raise SystemExit(f"Missing required input: {required}")

    context = prepare_context(metrics_csv, hyp_csv, ground_truth_csv)
    markdown = render_markdown(context, charts_dir)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
