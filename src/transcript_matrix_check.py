"""Check transcript-matrix completeness and duplicate rows."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = ROOT / "audio" / "transcripts.csv"
DEFAULT_HYP_CSV = ROOT / "results" / "transcripts.csv"
DEFAULT_METRICS_CSV = ROOT / "results" / "metrics.csv"
DEFAULT_OUTPUT = ROOT / "results" / "transcript_matrix_check.md"


def _resolve(path_arg: str | None, default_path: Path) -> Path:
    if path_arg:
        path = Path(path_arg)
        return path if path.is_absolute() else ROOT / path
    return default_path


def _parse_models(model_arg: str | None, hyp: pd.DataFrame, metrics: pd.DataFrame) -> list[str]:
    if model_arg:
        return [item.strip() for item in model_arg.split(",") if item.strip()]
    inferred = sorted(
        set(hyp.get("model", pd.Series(dtype=str)).dropna().astype(str))
        | set(metrics.get("model", pd.Series(dtype=str)).dropna().astype(str))
    )
    return inferred


def build_summary(manifest: pd.DataFrame, hyp: pd.DataFrame, metrics: pd.DataFrame, models: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    expected_files = manifest["file"].dropna().astype(str).tolist()
    rows: list[dict[str, object]] = []
    missing_rows: list[dict[str, str]] = []

    for model in models:
        model_hyp = hyp[hyp["model"].astype(str) == model].copy() if not hyp.empty else pd.DataFrame(columns=["file", "error"])
        model_metrics = metrics[metrics["model"].astype(str) == model].copy() if not metrics.empty else pd.DataFrame(columns=["file", "wer"])

        duplicate_transcripts = int(model_hyp.duplicated(subset=["file"]).sum()) if not model_hyp.empty else 0
        error_rows = (
            int(model_hyp["error"].fillna("").astype(str).str.strip().ne("").sum())
            if "error" in model_hyp.columns and not model_hyp.empty
            else 0
        )
        scored_rows = int(model_metrics["wer"].notna().sum()) if "wer" in model_metrics.columns and not model_metrics.empty else 0

        hyp_files = set(model_hyp["file"].dropna().astype(str))
        metric_files = set(model_metrics["file"].dropna().astype(str))
        missing_transcripts = sorted(set(expected_files) - hyp_files)
        missing_metrics = sorted(file_name for file_name in hyp_files if file_name not in metric_files)

        for file_name in missing_transcripts:
            missing_rows.append({"model": model, "kind": "missing_transcript", "file": file_name})
        for file_name in missing_metrics:
            missing_rows.append({"model": model, "kind": "missing_metric", "file": file_name})

        rows.append(
            {
                "model": model,
                "expected_files": len(expected_files),
                "transcript_rows": len(model_hyp),
                "duplicate_transcript_rows": duplicate_transcripts,
                "error_rows": error_rows,
                "scored_rows": scored_rows,
                "missing_transcripts": len(missing_transcripts),
                "missing_metrics": len(missing_metrics),
            }
        )

    return pd.DataFrame(rows), pd.DataFrame(missing_rows)


def render_markdown(summary: pd.DataFrame, missing_rows: pd.DataFrame) -> str:
    lines = ["# Transcript Matrix Check", ""]
    if summary.empty:
        lines.extend(["No model rows are available yet.", ""])
        return "\n".join(lines)

    lines.extend(["## Summary", "", summary.to_markdown(index=False), "", "## Missing Rows", ""])
    if missing_rows.empty:
        lines.append("- None")
    else:
        lines.append(missing_rows.to_markdown(index=False))
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check transcript-matrix completeness and duplicates.")
    parser.add_argument("--transcripts-csv", default=None, help="Manifest path. Defaults to audio/transcripts.csv.")
    parser.add_argument("--hyp-csv", default=None, help="Transcript rows CSV. Defaults to results/transcripts.csv.")
    parser.add_argument("--metrics-csv", default=None, help="Metrics CSV. Defaults to results/metrics.csv.")
    parser.add_argument("--models", default=None, help="Optional comma-separated model list to enforce.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Markdown output path.")
    args = parser.parse_args(argv)

    manifest_path = _resolve(args.transcripts_csv, DEFAULT_MANIFEST)
    hyp_csv = _resolve(args.hyp_csv, DEFAULT_HYP_CSV)
    metrics_csv = _resolve(args.metrics_csv, DEFAULT_METRICS_CSV)
    output_path = _resolve(args.output, DEFAULT_OUTPUT)

    if not manifest_path.exists():
        raise SystemExit(f"Missing manifest: {manifest_path}")

    manifest = pd.read_csv(manifest_path)
    hyp = pd.read_csv(hyp_csv) if hyp_csv.exists() else pd.DataFrame(columns=["model", "file", "error"])
    metrics = pd.read_csv(metrics_csv) if metrics_csv.exists() else pd.DataFrame(columns=["model", "file", "wer"])
    models = _parse_models(args.models, hyp, metrics)
    if not models:
        raise SystemExit("No models were provided or inferred yet.")

    summary, missing_rows = build_summary(manifest, hyp, metrics, models)
    markdown = render_markdown(summary, missing_rows)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
