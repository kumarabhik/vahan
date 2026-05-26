"""Draft a concise recommendation from results/metrics.csv."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
METRICS_CSV = ROOT / "results" / "metrics.csv"
DEFAULT_OUTPUT = ROOT / "results" / "recommendation.md"


def summarize_models(df: pd.DataFrame) -> pd.DataFrame:
    summary = (
        df.groupby("model")
        .agg(
            wer=("wer", "mean"),
            cer=("cer", "mean"),
            hit=("hit", "mean"),
            fuzzy_hit=("fuzzy_hit", "mean"),
            phonetic_hit=("phonetic_hit", "mean"),
            avg_latency_ms=("latency_ms", "mean"),
        )
        .reset_index()
    )
    return summary


def choose_default_model(summary: pd.DataFrame) -> pd.Series:
    ranked = summary.sort_values(
        by=["hit", "fuzzy_hit", "phonetic_hit", "wer", "avg_latency_ms"],
        ascending=[False, False, False, True, True],
    ).reset_index(drop=True)
    return ranked.iloc[0]


def choose_fallback_model(summary: pd.DataFrame, default_model: pd.Series) -> pd.Series:
    other_models = summary[summary["model"] != default_model["model"]].copy()
    if other_models.empty:
        return default_model

    hit_floor = max(float(default_model["hit"]) - 0.15, 0.0)
    candidates = other_models[other_models["hit"] >= hit_floor].copy()
    if candidates.empty:
        candidates = other_models

    candidates = candidates.sort_values(
        by=["avg_latency_ms", "hit", "fuzzy_hit", "wer"],
        ascending=[True, False, False, True],
    )
    return candidates.iloc[0]


def render_markdown(summary: pd.DataFrame) -> str:
    default_model = choose_default_model(summary)
    fallback_model = choose_fallback_model(summary, default_model)

    lines = [
        "# Recommendation Draft",
        "",
        "## Evidence Table",
        "",
        summary.round(3).to_markdown(index=False),
        "",
        "## Recommendation",
        "",
        f"- Default model: `{default_model['model']}` because it leads on hit-oriented accuracy metrics.",
        (
            f"- Fallback model: `{fallback_model['model']}` because it is the fastest acceptable option "
            "when latency matters more than absolute accuracy."
        ),
        (
            "- Keep the locality post-processing layer: exact hit, fuzzy hit, and phonetic hit are already "
            "implemented and should remain part of the production extraction step."
        ),
        (
            "- Revisit the choice if phone-condition or whisper-condition behavior contradicts the overall "
            "winner once the self-recorded 30-file benchmark is complete."
        ),
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Draft a recommendation from metrics.csv.")
    parser.add_argument(
        "--metrics-csv",
        type=str,
        default=None,
        help="Alternate metrics CSV relative to repo root. Defaults to results/metrics.csv.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=str(DEFAULT_OUTPUT),
        help="Markdown output path. Defaults to results/recommendation.md.",
    )
    args = parser.parse_args(argv)

    metrics_csv = ROOT / args.metrics_csv if args.metrics_csv else METRICS_CSV
    if not metrics_csv.exists():
        raise SystemExit(f"Missing {metrics_csv}. Run evaluate first.")

    df = pd.read_csv(metrics_csv).dropna(subset=["wer"]).copy()
    if df.empty:
        raise SystemExit("metrics.csv has no scored rows to summarize.")

    summary = summarize_models(df)
    markdown = render_markdown(summary)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
