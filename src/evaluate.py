"""Compute metrics from cached transcripts and ground truth."""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from .metrics import compute

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
GT_CSV = ROOT / "audio" / "transcripts.csv"
HYP_CSV = ROOT / "results" / "transcripts.csv"
METRICS_CSV = ROOT / "results" / "metrics.csv"
SUMMARY_MD = ROOT / "results" / "summary.md"


def resolve_ground_truth_csv(ground_truth_csv_arg: str | None) -> Path:
    if ground_truth_csv_arg:
        return ROOT / ground_truth_csv_arg
    return GT_CSV


def resolve_hyp_csv(hyp_csv_arg: str | None) -> Path:
    if hyp_csv_arg:
        return ROOT / hyp_csv_arg
    return HYP_CSV


def resolve_metrics_csv(metrics_csv_arg: str | None) -> Path:
    if metrics_csv_arg:
        return ROOT / metrics_csv_arg
    return METRICS_CSV


def resolve_summary_md(summary_md_arg: str | None) -> Path:
    if summary_md_arg:
        return ROOT / summary_md_arg
    return SUMMARY_MD


def build_summary_tables(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    scored = df.dropna(subset=["wer"]).copy()
    if scored.empty:
        return {}

    per_model = (
        scored.groupby("model")
        .agg(
            wer=("wer", "mean"),
            cer=("cer", "mean"),
            hit=("hit", "mean"),
            fuzzy_hit=("fuzzy_hit", "mean"),
            phonetic_hit=("phonetic_hit", "mean"),
            avg_latency_ms=("latency_ms", "mean"),
        )
        .round(3)
        .reset_index()
    )
    per_condition = (
        scored.pivot_table(index="condition", columns="model", values="wer", aggfunc="mean")
        .round(3)
    )
    locality_hit = scored.groupby("locality")["hit"].mean().sort_values()
    hardest = locality_hit.head(5).round(3).rename("avg_hit").reset_index()
    easiest = locality_hit.tail(5).sort_values(ascending=False).round(3).rename("avg_hit").reset_index()
    per_language = (
        scored.groupby(["language", "model"])
        .agg(
            wer=("wer", "mean"),
            hit=("hit", "mean"),
            fuzzy_hit=("fuzzy_hit", "mean"),
            phonetic_hit=("phonetic_hit", "mean"),
        )
        .round(3)
        .reset_index()
    )
    return {
        "per_model": per_model,
        "per_condition": per_condition,
        "hardest_localities": hardest,
        "easiest_localities": easiest,
        "per_language": per_language,
    }


def write_summary_md(df: pd.DataFrame, destination: Path) -> None:
    tables = build_summary_tables(df)
    lines = ["# Results Summary", ""]
    if not tables:
        lines.append("No scored rows are available yet.")
        destination.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return

    lines.extend(
        [
            "## Per-model summary",
            "",
            tables["per_model"].to_markdown(index=False),
            "",
            "## Per-condition WER matrix",
            "",
            tables["per_condition"].to_markdown(),
            "",
            "## Top 5 hardest localities",
            "",
            tables["hardest_localities"].to_markdown(index=False),
            "",
            "## Bottom 5 easiest localities",
            "",
            tables["easiest_localities"].to_markdown(index=False),
            "",
            "## Per-language breakdown",
            "",
            tables["per_language"].to_markdown(index=False),
            "",
        ]
    )
    destination.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Compute metrics from cached transcripts and ground truth.")
    parser.add_argument(
        "--ground-truth-csv",
        type=str,
        default=None,
        help="Optional alternate ground-truth manifest. Defaults to audio/transcripts.csv.",
    )
    parser.add_argument(
        "--hyp-csv",
        type=str,
        default=None,
        help="Optional alternate transcript rows CSV. Defaults to results/transcripts.csv.",
    )
    parser.add_argument(
        "--metrics-csv",
        type=str,
        default=None,
        help="Optional alternate metrics CSV output. Defaults to results/metrics.csv.",
    )
    parser.add_argument(
        "--summary-md",
        type=str,
        default=None,
        help="Optional alternate markdown summary output. Defaults to results/summary.md.",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    ground_truth_csv = resolve_ground_truth_csv(args.ground_truth_csv)
    hyp_csv = resolve_hyp_csv(args.hyp_csv)
    metrics_csv = resolve_metrics_csv(args.metrics_csv)
    summary_md = resolve_summary_md(args.summary_md)
    if not ground_truth_csv.exists():
        log.error("Missing %s", ground_truth_csv)
        return 1
    if not hyp_csv.exists():
        log.error("Missing %s - run run_benchmark first.", hyp_csv)
        return 1

    gt = pd.read_csv(ground_truth_csv)
    hyp = pd.read_csv(hyp_csv)

    merged = hyp.merge(
        gt[["file", "ground_truth_transcript", "ground_truth_locality_canonical"]],
        on="file",
        how="left",
    )

    rows: list[dict] = []
    for _, row in merged.iterrows():
        ref = row.get("ground_truth_transcript")
        if not isinstance(ref, str) or not ref.strip():
            log.warning("no ground truth for file=%s - skipping", row["file"])
            continue

        error = row.get("error")
        if isinstance(error, str) and error.strip():
            rows.append(
                {
                    "model": row["model"],
                    "file": row["file"],
                    "locality": row.get("locality"),
                    "condition": row.get("condition"),
                    "language": row.get("language"),
                    "wer": pd.NA,
                    "cer": pd.NA,
                    "hit": pd.NA,
                    "fuzzy_hit": pd.NA,
                    "phonetic_hit": pd.NA,
                    "latency_ms": row.get("latency_ms"),
                    "error": error,
                }
            )
            continue

        canonical_value = row.get("ground_truth_locality_canonical")
        canonical = canonical_value if isinstance(canonical_value, str) else ""
        hypothesis = row["hypothesis"] if isinstance(row["hypothesis"], str) else ""
        metrics = compute(reference=ref, hypothesis=hypothesis, canonical=canonical)
        rows.append(
            {
                "model": row["model"],
                "file": row["file"],
                "locality": row.get("locality"),
                "condition": row.get("condition"),
                "language": row.get("language"),
                "wer": metrics.wer,
                "cer": metrics.cer,
                "hit": metrics.hit,
                "fuzzy_hit": metrics.fuzzy_hit,
                "phonetic_hit": metrics.phonetic_hit,
                "latency_ms": row.get("latency_ms"),
                "error": row.get("error"),
            }
        )

    out = pd.DataFrame(rows)
    metrics_csv.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(metrics_csv, index=False, encoding="utf-8")
    log.info("wrote %d rows -> %s", len(out), metrics_csv)

    write_summary_md(out, summary_md)
    log.info("wrote summary -> %s", summary_md)

    scored = out.dropna(subset=["wer"])
    if not scored.empty:
        summary = (
            scored.groupby("model")
            .agg(
                wer=("wer", "mean"),
                cer=("cer", "mean"),
                hit=("hit", "mean"),
                fuzzy_hit=("fuzzy_hit", "mean"),
                phonetic_hit=("phonetic_hit", "mean"),
                avg_latency_ms=("latency_ms", "mean"),
            )
            .round(3)
        )
        log.info("\n%s", summary.to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
