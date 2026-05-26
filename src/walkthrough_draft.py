"""Generate a measured-output talk track for the walkthrough."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from .report_context import DEFAULT_GT_CSV, DEFAULT_HYP_CSV, DEFAULT_METRICS_CSV, prepare_context

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "results" / "walkthrough_draft.md"
DEFAULT_CHARTS_DIR = ROOT / "charts"


def _chart_label(charts_dir: Path, file_name: str) -> str:
    chart_path = charts_dir / file_name
    try:
        display = chart_path.relative_to(ROOT)
    except ValueError:
        display = chart_path
    return f"`{display}`" if chart_path.exists() else f"`{display}` (not generated yet)"


def _example_line(row: pd.Series) -> str:
    locality = str(row.get("locality", "")).strip() or "unknown locality"
    return (
        f"`{row['model']}` on `{row['file']}` under `{row['condition']}` missed `{locality}` "
        f"with WER {row['wer']:.3f}."
    )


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
    hardest_condition = per_condition.sort_values(["hit", "wer"], ascending=[True, False]).iloc[0]

    lines = [
        "# Walkthrough Draft",
        "",
        "## Slide 1 - Problem",
        "- We are not solving generic transcription quality. We are testing whether the system can recover Bangalore locality names reliably enough for hiring operations.",
        "",
        "## Slide 2 - Dataset",
        f"- Current scored rows: {len(scored)}.",
        f"- Conditions represented right now: {', '.join(context['conditions']) if context['conditions'] else 'none'}.",
        f"- Languages represented right now: {', '.join(context['languages']) if context['languages'] else 'none'}.",
        "",
        "## Slide 3 - Models",
        f"- Models in the current run: {', '.join(summary['model'].astype(str))}.",
        "",
        "## Slide 4 - Metrics",
        "- Lead with locality hit, then use WER, latency, and cost to explain tradeoffs.",
        "",
        "## Slide 5 - Accuracy",
        f"- Chart: {_chart_label(charts_dir, 'wer_by_model.png')}",
        f"- Best current WER is `{best_wer_row['model']}` at {best_wer_row['wer']:.3f}.",
        "",
        "## Slide 6 - Business Metric",
        f"- Chart: {_chart_label(charts_dir, 'locality_hit_by_model.png')}",
        f"- Best current locality-hit model is `{default_model['model']}` at {default_model['hit']:.3f}.",
        "",
        "## Slide 7 - Failure Analysis",
    ]
    if examples.empty:
        lines.append("- No failure examples are available yet.")
    else:
        for _, row in examples.head(2).iterrows():
            lines.append(f"- {_example_line(row)}")

    lines.extend(["", "## Slide 8 - Insight"])
    if not hardest_localities.empty:
        hardest = hardest_localities.iloc[0]
        lines.append(
            f"- The hardest locality in the current run is `{hardest['locality']}` with average hit {hardest['hit']:.3f}."
        )
    else:
        lines.append(
            f"- The toughest current condition is `{hardest_condition['condition']}`, so that should drive the next debugging pass."
        )

    lines.extend(
        [
            "",
            "## Slide 9 - Recommendation",
            f"- Ship `{default_model['model']}` as the default.",
            f"- Keep `{fallback_model['model']}` ready when latency matters more than absolute hit rate.",
            "",
            "## Slide 10 - Limits and Next Step",
        ]
    )
    if notes:
        lines.extend(f"- {note}" for note in notes)
    else:
        lines.append("- No special caveats beyond the measured sample.")
    lines.append("- Update this draft after the self-recorded 30-file run so the final talk track reflects the real benchmark.")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate a walkthrough talk track from measured outputs.")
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
