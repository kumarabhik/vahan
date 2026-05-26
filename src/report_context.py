"""Condense current benchmark outputs into a report-writing brief."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from .recommend import choose_default_model, choose_fallback_model, summarize_models

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "results" / "report_context.md"
DEFAULT_METRICS_CSV = ROOT / "results" / "metrics.csv"
DEFAULT_HYP_CSV = ROOT / "results" / "transcripts.csv"
DEFAULT_GT_CSV = ROOT / "audio" / "transcripts.csv"


def load_candidate_examples(metrics_csv: Path, hyp_csv: Path, ground_truth_csv: Path) -> pd.DataFrame:
    metrics = pd.read_csv(metrics_csv)
    hypotheses = pd.read_csv(hyp_csv)
    ground_truth = pd.read_csv(ground_truth_csv)

    merged = (
        metrics.merge(hypotheses[["model", "file", "hypothesis"]], on=["model", "file"], how="left")
        .merge(
            ground_truth[["file", "ground_truth_transcript", "ground_truth_locality_canonical"]],
            on="file",
            how="left",
        )
        .rename(
            columns={
                "hypothesis": "hyp",
                "ground_truth_transcript": "ref",
                "ground_truth_locality_canonical": "canonical",
            }
        )
    )
    merged = merged[merged["error"].isna()].dropna(subset=["wer"]).copy()
    merged["locality"] = merged["locality"].fillna("").astype(str)
    return merged.sort_values(["wer", "latency_ms"], ascending=[False, False]).head(3)


def prepare_context(metrics_csv: Path, hyp_csv: Path, ground_truth_csv: Path) -> dict[str, object]:
    scored = pd.read_csv(metrics_csv).dropna(subset=["wer"]).copy()
    if scored.empty:
        raise SystemExit("metrics.csv has no scored rows to summarize.")

    summary_raw = summarize_models(scored)
    default_model = choose_default_model(summary_raw)
    fallback_model = choose_fallback_model(summary_raw, default_model)
    summary = summary_raw.round(3)
    per_condition = (
        scored.groupby("condition")
        .agg(
            rows=("file", "count"),
            wer=("wer", "mean"),
            hit=("hit", "mean"),
            fuzzy_hit=("fuzzy_hit", "mean"),
            phonetic_hit=("phonetic_hit", "mean"),
            latency_ms=("latency_ms", "mean"),
        )
        .round(3)
        .reset_index()
        .sort_values(["hit", "wer"], ascending=[False, True])
    )
    per_language = (
        scored.groupby("language")
        .agg(rows=("file", "count"), wer=("wer", "mean"), hit=("hit", "mean"))
        .round(3)
        .reset_index()
    )

    locality_rows = scored.dropna(subset=["locality"]).copy()
    locality_rows["locality"] = locality_rows["locality"].astype(str).str.strip()
    locality_rows = locality_rows[locality_rows["locality"] != ""]
    hardest_localities = (
        locality_rows.groupby("locality")["hit"].mean().sort_values().head(5).round(3).reset_index()
        if not locality_rows.empty
        else pd.DataFrame(columns=["locality", "hit"])
    )

    examples = load_candidate_examples(metrics_csv, hyp_csv, ground_truth_csv)
    conditions = sorted(value for value in scored["condition"].dropna().astype(str).unique())
    languages = sorted(value for value in scored["language"].dropna().astype(str).unique())

    notes: list[str] = []
    if conditions == ["external"]:
        notes.append("Current metrics are from the external smoke subset, not the self-recorded benchmark.")
    if len(summary) < 2:
        notes.append("Only one model is present, so recommendation language is still provisional.")
    if hardest_localities.empty:
        notes.append("No populated locality column is available yet, so locality-difficulty claims must wait.")

    return {
        "scored": scored,
        "summary": summary.sort_values(["hit", "wer"], ascending=[False, True]).reset_index(drop=True),
        "default_model": default_model,
        "fallback_model": fallback_model,
        "per_condition": per_condition,
        "per_language": per_language,
        "hardest_localities": hardest_localities,
        "examples": examples,
        "conditions": conditions,
        "languages": languages,
        "notes": notes,
    }


def render_markdown(context: dict[str, object]) -> str:
    scored = context["scored"]
    summary = context["summary"]
    default_model = context["default_model"]
    fallback_model = context["fallback_model"]
    per_condition = context["per_condition"]
    per_language = context["per_language"]
    hardest_localities = context["hardest_localities"]
    examples = context["examples"]
    conditions = context["conditions"]
    languages = context["languages"]
    notes = context["notes"]

    lines = [
        "# Report Context",
        "",
        f"- Scored rows: {len(scored)}",
        f"- Models present: {', '.join(summary['model'].astype(str))}",
        f"- Conditions present: {', '.join(conditions) if conditions else 'none'}",
        f"- Languages present: {', '.join(languages) if languages else 'none'}",
        "",
        "## Recommendation anchor",
        "",
        f"- Provisional default: `{default_model['model']}` (hit={default_model['hit']:.3f}, wer={default_model['wer']:.3f}).",
        f"- Provisional fallback: `{fallback_model['model']}` (latency_ms={fallback_model['avg_latency_ms']:.1f}).",
        "",
        "## Per-model table",
        "",
        summary.to_markdown(index=False),
        "",
        "## Condition readout",
        "",
        per_condition.to_markdown(index=False),
        "",
        "## Language readout",
        "",
        per_language.to_markdown(index=False),
        "",
        "## Hardest localities",
        "",
    ]

    if hardest_localities.empty:
        lines.append("- Not available yet.")
    else:
        lines.append(hardest_localities.to_markdown(index=False))

    lines.extend(["", "## Candidate failure examples", ""])
    if examples.empty:
        lines.append("- No failure examples available yet.")
    else:
        lines.append(
            examples[
                ["model", "file", "condition", "locality", "ref", "hyp", "wer"]
            ].to_markdown(index=False)
        )

    lines.extend(["", "## Notes", ""])
    if notes:
        lines.extend(f"- {note}" for note in notes)
    else:
        lines.append("- None")
    lines.append("- Replace report placeholders only with numbers copied from these tables or results/summary.md.")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create a compact report-writing brief from current outputs.")
    parser.add_argument("--metrics-csv", default=str(DEFAULT_METRICS_CSV), help="Metrics CSV path.")
    parser.add_argument("--hyp-csv", default=str(DEFAULT_HYP_CSV), help="Transcript CSV path.")
    parser.add_argument("--ground-truth-csv", default=str(DEFAULT_GT_CSV), help="Ground-truth manifest path.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Markdown output path.")
    args = parser.parse_args(argv)

    metrics_csv = Path(args.metrics_csv)
    hyp_csv = Path(args.hyp_csv)
    ground_truth_csv = Path(args.ground_truth_csv)
    output_path = Path(args.output)

    metrics_csv = ROOT / metrics_csv if not metrics_csv.is_absolute() else metrics_csv
    hyp_csv = ROOT / hyp_csv if not hyp_csv.is_absolute() else hyp_csv
    ground_truth_csv = ROOT / ground_truth_csv if not ground_truth_csv.is_absolute() else ground_truth_csv
    output_path = ROOT / output_path if not output_path.is_absolute() else output_path

    for required in [metrics_csv, hyp_csv, ground_truth_csv]:
        if not required.exists():
            raise SystemExit(f"Missing required input: {required}")

    context = prepare_context(metrics_csv, hyp_csv, ground_truth_csv)
    markdown = render_markdown(context)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
