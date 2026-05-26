"""Generate copy-ready report snippets from measured outputs."""
from __future__ import annotations

import argparse
from pathlib import Path

from .report_context import (
    DEFAULT_GT_CSV,
    DEFAULT_HYP_CSV,
    DEFAULT_METRICS_CSV,
    prepare_context,
)

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "results" / "report_snippets.md"


def render_markdown(context: dict[str, object]) -> str:
    summary = context["summary"]
    default_model = context["default_model"]
    fallback_model = context["fallback_model"]
    examples = context["examples"]
    notes = context["notes"]

    leaderboard = summary.sort_values(["hit", "fuzzy_hit", "wer"], ascending=[False, False, True]).reset_index(
        drop=True
    )
    leader = leaderboard.iloc[0]

    lines = [
        "# Report Snippets",
        "",
        "## TL;DR candidate",
        "",
        (
            f"`{leader['model']}` is the current default pick because it leads on locality hit-oriented accuracy "
            f"while `{fallback_model['model']}` remains the fallback when lower latency matters more than best-case accuracy."
        ),
        "",
        "## Headline result bullets",
        "",
        f"- Current best model: `{default_model['model']}` with hit {default_model['hit']:.3f} and WER {default_model['wer']:.3f}.",
        f"- Fastest acceptable fallback: `{fallback_model['model']}` at {fallback_model['avg_latency_ms']:.1f} ms average latency.",
        f"- Models scored so far: {', '.join(leaderboard['model'].astype(str))}.",
        "",
        "## Failure analysis bullets",
        "",
    ]

    if examples.empty:
        lines.append("- No joined failure examples are available yet.")
    else:
        for _, row in examples.head(3).iterrows():
            locality = str(row.get("locality") or "").strip() or "unknown locality"
            lines.append(
                f"- `{row['model']}` on `{row['file']}` ({row['condition']}) missed `{locality}` with WER {row['wer']:.3f}."
            )

    lines.extend(["", "## Recommendation paragraph candidate", ""])
    lines.append(
        (
            f"We would ship `{default_model['model']}` as the default recognition path today, keep the existing "
            "exact-plus-fuzzy-plus-phonetic locality post-processing layer, and reserve "
            f"`{fallback_model['model']}` for tighter latency budgets or weaker hardware environments."
        )
    )
    lines.extend(["", "## Caveats", ""])
    if notes:
        lines.extend(f"- {note}" for note in notes)
    else:
        lines.append("- None.")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate copy-ready report snippets from current outputs.")
    parser.add_argument("--metrics-csv", default=str(DEFAULT_METRICS_CSV), help="Metrics CSV path.")
    parser.add_argument("--hyp-csv", default=str(DEFAULT_HYP_CSV), help="Transcript CSV path.")
    parser.add_argument("--ground-truth-csv", default=str(DEFAULT_GT_CSV), help="Ground-truth manifest path.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Markdown output path.")
    args = parser.parse_args(argv)

    metrics_csv = ROOT / args.metrics_csv if not Path(args.metrics_csv).is_absolute() else Path(args.metrics_csv)
    hyp_csv = ROOT / args.hyp_csv if not Path(args.hyp_csv).is_absolute() else Path(args.hyp_csv)
    ground_truth_csv = (
        ROOT / args.ground_truth_csv if not Path(args.ground_truth_csv).is_absolute() else Path(args.ground_truth_csv)
    )
    output_path = ROOT / args.output if not Path(args.output).is_absolute() else Path(args.output)

    for required in [metrics_csv, hyp_csv, ground_truth_csv]:
        if not required.exists():
            raise SystemExit(f"Missing required input: {required}")

    context = prepare_context(metrics_csv, hyp_csv, ground_truth_csv)
    markdown = render_markdown(context)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
