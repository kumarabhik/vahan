"""Score locality recognition using only canonical locality labels."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .metrics import locality_fuzzy_hit, locality_hit, locality_phonetic_hit

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = ROOT / "audio" / "transcripts.csv"
DEFAULT_HYP_CSV = ROOT / "results" / "transcripts.csv"
DEFAULT_OUTPUT_MD = ROOT / "results" / "locality_only_summary.md"
DEFAULT_OUTPUT_CSV = ROOT / "results" / "locality_only_scores.csv"


def _resolve(path_arg: str, default_path: Path) -> Path:
    path = Path(path_arg)
    if path == Path(str(default_path)):
        return default_path
    return path if path.is_absolute() else ROOT / path


def _clean_text(value: object) -> str:
    if pd.isna(value):
        return ""
    return str(value).strip()


def build_scores(manifest_path: Path, hyp_csv: Path) -> pd.DataFrame:
    manifest = pd.read_csv(manifest_path).copy()
    hypotheses = pd.read_csv(hyp_csv).copy()
    merged = hypotheses.merge(
        manifest[["file", "ground_truth_locality_canonical"]],
        on="file",
        how="left",
    )

    rows: list[dict[str, object]] = []
    for _, row in merged.iterrows():
        error = _clean_text(row.get("error", ""))
        hypothesis = _clean_text(row.get("hypothesis", ""))
        canonical = _clean_text(row.get("ground_truth_locality_canonical", ""))
        has_error = bool(error)

        rows.append(
            {
                "model": _clean_text(row.get("model", "")),
                "file": _clean_text(row.get("file", "")),
                "locality": _clean_text(row.get("locality", "")),
                "condition": _clean_text(row.get("condition", "")),
                "language": _clean_text(row.get("language", "")),
                "canonical_locality": canonical,
                "hypothesis": hypothesis,
                "latency_ms": row.get("latency_ms", ""),
                "error": error,
                "has_error": has_error,
                "hit": pd.NA if has_error else locality_hit(hypothesis, canonical),
                "fuzzy_hit": pd.NA if has_error else locality_fuzzy_hit(hypothesis, canonical),
                "phonetic_hit": pd.NA if has_error else locality_phonetic_hit(hypothesis, canonical),
            }
        )

    return pd.DataFrame(rows)


def summarize_models(df: pd.DataFrame) -> pd.DataFrame:
    summary = (
        df.groupby("model")
        .agg(
            rows=("file", "count"),
            usable_rows=("hit", "count"),
            error_rows=("has_error", "sum"),
            exact_hit=("hit", "mean"),
            fuzzy_hit=("fuzzy_hit", "mean"),
            phonetic_hit=("phonetic_hit", "mean"),
            avg_latency_ms=("latency_ms", "mean"),
        )
        .reset_index()
    )
    return summary.sort_values(
        by=["exact_hit", "fuzzy_hit", "phonetic_hit", "avg_latency_ms"],
        ascending=[False, False, False, True],
    ).reset_index(drop=True)


def choose_default_model(summary: pd.DataFrame) -> pd.Series:
    ranked = summary.sort_values(
        by=["exact_hit", "fuzzy_hit", "phonetic_hit", "avg_latency_ms"],
        ascending=[False, False, False, True],
    ).reset_index(drop=True)
    return ranked.iloc[0]


def choose_fallback_model(summary: pd.DataFrame, default_model: pd.Series) -> pd.Series:
    other_models = summary[summary["model"] != default_model["model"]].copy()
    if other_models.empty:
        return default_model

    hit_floor = max(float(default_model["exact_hit"]) - 0.15, 0.0)
    candidates = other_models[other_models["exact_hit"] >= hit_floor].copy()
    if candidates.empty:
        candidates = other_models

    candidates = candidates.sort_values(
        by=["avg_latency_ms", "exact_hit", "fuzzy_hit", "phonetic_hit"],
        ascending=[True, False, False, False],
    )
    return candidates.iloc[0]


def render_markdown(df: pd.DataFrame, summary: pd.DataFrame, default_model: pd.Series, fallback_model: pd.Series) -> str:
    usable = df.dropna(subset=["hit"]).copy()
    per_condition = (
        usable.groupby(["condition", "model"])
        .agg(
            rows=("file", "count"),
            exact_hit=("hit", "mean"),
            fuzzy_hit=("fuzzy_hit", "mean"),
            phonetic_hit=("phonetic_hit", "mean"),
        )
        .round(3)
        .reset_index()
        .sort_values(["condition", "exact_hit"], ascending=[True, False])
    )
    hardest = (
        usable.groupby("locality")["hit"].mean().sort_values().head(5).round(3).reset_index()
        if not usable.empty
        else pd.DataFrame(columns=["locality", "hit"])
    )

    lines = [
        "# Locality-Only Summary",
        "",
        "This is a provisional analysis using only `ground_truth_locality_canonical`.",
        "WER, CER, and transcript-level failure analysis still require manual confirmation of `ground_truth_transcript` in `audio/transcripts.csv`.",
        "",
        "## Provisional recommendation",
        "",
        (
            f"- Default model: `{default_model['model']}` "
            f"(exact_hit={default_model['exact_hit']:.3f}, fuzzy_hit={default_model['fuzzy_hit']:.3f}, "
            f"avg_latency_ms={default_model['avg_latency_ms']:.1f})."
        ),
        (
            f"- Fallback model: `{fallback_model['model']}` "
            f"(exact_hit={fallback_model['exact_hit']:.3f}, avg_latency_ms={fallback_model['avg_latency_ms']:.1f})."
        ),
        "",
        "## Per-model summary",
        "",
        summary.round(3).to_markdown(index=False),
        "",
        "## Per-condition summary",
        "",
    ]

    if per_condition.empty:
        lines.append("- No usable rows yet.")
    else:
        lines.append(per_condition.to_markdown(index=False))

    lines.extend(["", "## Hardest localities so far", ""])
    if hardest.empty:
        lines.append("- No usable rows yet.")
    else:
        lines.append(hardest.to_markdown(index=False))

    lines.extend(
        [
            "",
            "## Notes",
            "",
            f"- Total transcript rows merged: {len(df)}",
            f"- Usable rows without model/API errors: {len(usable)}",
            "- Treat this as the business-metric preview, not the final report table.",
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create a locality-only benchmark summary.")
    parser.add_argument("--transcripts-csv", default=str(DEFAULT_MANIFEST), help="Manifest path.")
    parser.add_argument("--hyp-csv", default=str(DEFAULT_HYP_CSV), help="Model transcript CSV path.")
    parser.add_argument("--output-md", default=str(DEFAULT_OUTPUT_MD), help="Markdown output path.")
    parser.add_argument("--output-csv", default=str(DEFAULT_OUTPUT_CSV), help="CSV output path.")
    args = parser.parse_args(argv)

    manifest_path = _resolve(args.transcripts_csv, DEFAULT_MANIFEST)
    hyp_csv = _resolve(args.hyp_csv, DEFAULT_HYP_CSV)
    output_md = _resolve(args.output_md, DEFAULT_OUTPUT_MD)
    output_csv = _resolve(args.output_csv, DEFAULT_OUTPUT_CSV)

    if not manifest_path.exists():
        raise SystemExit(f"Missing manifest: {manifest_path}")
    if not hyp_csv.exists():
        raise SystemExit(f"Missing transcript rows CSV: {hyp_csv}")

    df = build_scores(manifest_path, hyp_csv)
    usable = df.dropna(subset=["hit"]).copy()
    if usable.empty:
        raise SystemExit("No usable rows are available yet.")

    summary = summarize_models(df)
    default_model = choose_default_model(summary)
    fallback_model = choose_fallback_model(summary, default_model)
    markdown = render_markdown(df, summary, default_model, fallback_model)

    output_md.parent.mkdir(parents=True, exist_ok=True)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    output_md.write_text(markdown, encoding="utf-8")
    df.to_csv(output_csv, index=False)
    print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
