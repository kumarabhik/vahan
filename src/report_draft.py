"""Generate a measured-output report draft without touching report.md."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .report_context import DEFAULT_GT_CSV, DEFAULT_HYP_CSV, DEFAULT_METRICS_CSV, prepare_context

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "results" / "report_draft.md"
DEFAULT_CHARTS_DIR = ROOT / "charts"


def _chart_label(charts_dir: Path, file_name: str) -> str:
    chart_path = charts_dir / file_name
    try:
        display = chart_path.relative_to(ROOT)
    except ValueError:
        display = chart_path
    return f"`{display}`" if chart_path.exists() else f"`{display}` (not generated yet)"


def render_markdown(context: dict[str, object], charts_dir: Path) -> str:
    summary = context["summary"]
    per_condition = context["per_condition"]
    per_language = context["per_language"]
    hardest_localities = context["hardest_localities"]
    examples = context["examples"]
    default_model = context["default_model"]
    fallback_model = context["fallback_model"]
    notes = context["notes"]
    scored = context["scored"]

    lines = [
        "# Report Draft",
        "",
        "This draft is generated only from measured outputs. Review it, then copy the final wording into `report.md`.",
        "",
        "## TL;DR",
        "",
        (
            f"On {len(scored)} scored rows, `{default_model['model']}` is the current default because it leads "
            f"on locality hit ({default_model['hit']:.3f}) with WER {default_model['wer']:.3f}. "
            f"`{fallback_model['model']}` is the best current latency fallback at "
            f"{fallback_model['avg_latency_ms']:.1f} ms."
        ),
        "",
        "## 1. Headline Results",
        "",
        f"- WER chart: {_chart_label(charts_dir, 'wer_by_model.png')}",
        f"- Locality hit chart: {_chart_label(charts_dir, 'locality_hit_by_model.png')}",
        f"- Condition chart: {_chart_label(charts_dir, 'wer_by_condition.png')}",
        f"- Latency chart: {_chart_label(charts_dir, 'latency_by_model.png')}",
        "",
        summary.to_markdown(index=False),
        "",
        "## 2. Condition Breakdown",
        "",
        per_condition.to_markdown(index=False),
        "",
        "## 3. Language Breakdown",
        "",
        per_language.to_markdown(index=False),
        "",
        "## 4. Failure Examples",
        "",
    ]

    if examples.empty:
        lines.append("- No joined failure examples are available yet.")
    else:
        lines.append(
            examples[
                ["model", "file", "condition", "locality", "ref", "hyp", "wer"]
            ].to_markdown(index=False)
        )

    lines.extend(["", "## 5. Recommendation", ""])
    lines.extend(
        [
            f"- Default model: `{default_model['model']}`.",
            f"- Fallback model: `{fallback_model['model']}`.",
            "- Keep the locality-specific post-processing layer because hit-oriented metrics are the business target.",
        ]
    )

    lines.extend(["", "## 6. Hardest Localities", ""])
    if hardest_localities.empty:
        lines.append("- Not available yet.")
    else:
        lines.append(hardest_localities.to_markdown(index=False))

    lines.extend(["", "## 7. Caveats", ""])
    if notes:
        lines.extend(f"- {note}" for note in notes)
    else:
        lines.append("- None")
    lines.append("- Copy pricing separately from `report.md`; this draft only injects measured benchmark numbers.")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate a report draft from measured outputs.")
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
