"""Inspect and categorize the worst transcription failures."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from .normalize import normalize

ROOT = Path(__file__).resolve().parent.parent
GT_CSV = ROOT / "audio" / "transcripts.csv"
HYP_CSV = ROOT / "results" / "transcripts.csv"
METRICS_CSV = ROOT / "results" / "metrics.csv"
DEFAULT_OUTPUT = ROOT / "results" / "failure_examples.md"

DISPLAY_COLUMNS = [
    "model",
    "file",
    "condition",
    "language",
    "category",
    "locality",
    "ref",
    "hyp",
    "wer",
    "hit",
    "fuzzy_hit",
]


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


def load_failure_frame(metrics_csv: Path, hyp_csv: Path, ground_truth_csv: Path) -> pd.DataFrame:
    metrics = pd.read_csv(metrics_csv)
    hyp = pd.read_csv(hyp_csv)
    gt = pd.read_csv(ground_truth_csv)

    merged = metrics.merge(
        hyp[["model", "file", "hypothesis"]],
        on=["model", "file"],
        how="left",
    ).merge(
        gt[["file", "ground_truth_transcript", "ground_truth_locality_canonical"]],
        on="file",
        how="left",
    )
    merged = merged.rename(
        columns={
            "ground_truth_transcript": "ref",
            "ground_truth_locality_canonical": "canonical",
            "hypothesis": "hyp",
        }
    )
    for column_name in ["locality", "ref", "hyp"]:
        if column_name in merged.columns:
            merged[column_name] = merged[column_name].fillna("").astype(str)
    merged["category"] = merged.apply(classify_failure, axis=1)
    return merged


def classify_failure(row: pd.Series) -> str:
    condition = str(row.get("condition") or "").strip().lower()
    language = str(row.get("language") or "").strip().lower()
    ref_value = row.get("ref")
    locality_value = row.get("locality")
    ref = normalize(ref_value if isinstance(ref_value, str) else "")
    locality = normalize(locality_value if isinstance(locality_value, str) else "")
    fuzzy_hit = bool(row.get("fuzzy_hit")) if pd.notna(row.get("fuzzy_hit")) else False
    phonetic_hit = bool(row.get("phonetic_hit")) if pd.notna(row.get("phonetic_hit")) else False
    wer_value = float(row.get("wer")) if pd.notna(row.get("wer")) else 0.0

    if condition in {"noisy", "phone", "whisper"}:
        return condition
    if locality and len(locality.replace(" ", "")) >= 12:
        return "hard-locality"
    if language == "hinglish":
        return "code-switch"
    if fuzzy_hit or phonetic_hit:
        return "accent"
    if ref and len(ref.split()) <= 4 and wer_value >= 0.5:
        return "short-utterance"
    return "other"


def sort_failures(df: pd.DataFrame, sort_key: str) -> pd.DataFrame:
    if sort_key in {"wer", "cer", "latency_ms"}:
        return df.sort_values(sort_key, ascending=False, na_position="last")
    if sort_key in {"hit", "fuzzy_hit", "phonetic_hit"}:
        return df.sort_values(sort_key, ascending=True, na_position="last")
    raise ValueError(f"Unsupported sort key: {sort_key}")


def slice_failures(
    df: pd.DataFrame,
    top_n: int,
    sort_key: str,
    grouped_by: str | None,
) -> pd.DataFrame:
    ranked = sort_failures(df, sort_key)
    if grouped_by:
        return ranked.groupby(grouped_by, dropna=False, group_keys=False).head(top_n).reset_index(drop=True)
    return ranked.head(top_n).reset_index(drop=True)


def render_markdown(df: pd.DataFrame, sort_key: str, grouped_by: str | None) -> str:
    heading = "# Failure Examples"
    subtitle = f"Sorted by `{sort_key}`"
    if grouped_by:
        subtitle += f", grouped by `{grouped_by}`"
    lines = [heading, "", subtitle, ""]
    if df.empty:
        lines.append("No scored failures are available yet.")
        return "\n".join(lines) + "\n"
    lines.append(df[DISPLAY_COLUMNS].to_markdown(index=False))
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect worst transcription failures.")
    parser.add_argument("--top", type=int, default=5, help="Number of rows to show.")
    parser.add_argument(
        "--sort",
        default="wer",
        choices=["wer", "cer", "hit", "fuzzy_hit", "phonetic_hit", "latency_ms"],
        help="Metric to sort by.",
    )
    parser.add_argument("--filter-condition", default=None, help="Filter to one condition.")
    parser.add_argument(
        "--grouped-by",
        default=None,
        choices=["model", "condition", "language", "category"],
        help="Take the top N rows within each group.",
    )
    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT),
        help="Markdown file to write. Defaults to results/failure_examples.md.",
    )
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
        help="Optional alternate metrics CSV. Defaults to results/metrics.csv.",
    )
    args = parser.parse_args(argv)

    ground_truth_csv = resolve_ground_truth_csv(args.ground_truth_csv)
    hyp_csv = resolve_hyp_csv(args.hyp_csv)
    metrics_csv = resolve_metrics_csv(args.metrics_csv)
    if not metrics_csv.exists() or not hyp_csv.exists() or not ground_truth_csv.exists():
        raise SystemExit("Missing metrics/transcripts inputs. Run the pipeline and evaluation first.")

    df = load_failure_frame(metrics_csv, hyp_csv, ground_truth_csv)
    df = df[df["error"].isna()].copy()
    df = df.dropna(subset=["wer"])
    if args.filter_condition:
        df = df[df["condition"] == args.filter_condition].copy()

    failures = slice_failures(df, args.top, args.sort, args.grouped_by)
    markdown = render_markdown(failures, args.sort, args.grouped_by)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
