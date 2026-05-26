"""Summarize benchmark coverage across manifest rows, raw cache, transcripts, and metrics."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = ROOT / "audio" / "transcripts.csv"
DEFAULT_HYP_CSV = ROOT / "results" / "transcripts.csv"
DEFAULT_METRICS_CSV = ROOT / "results" / "metrics.csv"
DEFAULT_RAW_DIR = ROOT / "results" / "raw"
DEFAULT_OUTPUT = ROOT / "results" / "benchmark_matrix.md"


def _resolve(path_arg: str | None, default_path: Path) -> Path:
    if path_arg:
        path = Path(path_arg)
        return path if path.is_absolute() else ROOT / path
    return default_path


def _parse_raw_cache(raw_dir: Path) -> pd.DataFrame:
    rows: list[dict[str, str]] = []
    if not raw_dir.exists():
        return pd.DataFrame(columns=["model", "file_stem"])
    for path in sorted(raw_dir.glob("*.json")):
        if "__" not in path.stem:
            continue
        model, file_stem = path.stem.split("__", 1)
        rows.append({"model": model, "file_stem": file_stem})
    return pd.DataFrame(rows)


def build_summary(
    manifest_path: Path,
    hyp_csv: Path,
    metrics_csv: Path,
    raw_dir: Path,
) -> tuple[pd.DataFrame, dict[str, list[str]]]:
    manifest = pd.read_csv(manifest_path)
    hyp = pd.read_csv(hyp_csv) if hyp_csv.exists() else pd.DataFrame(columns=["model", "file", "error"])
    metrics = pd.read_csv(metrics_csv) if metrics_csv.exists() else pd.DataFrame(columns=["model", "file", "wer"])
    raw_cache = _parse_raw_cache(raw_dir)

    file_map = {Path(file_name).stem: str(file_name) for file_name in manifest["file"].dropna().astype(str)}
    models = sorted(
        set(hyp.get("model", pd.Series(dtype=str)).dropna().astype(str))
        | set(metrics.get("model", pd.Series(dtype=str)).dropna().astype(str))
        | set(raw_cache.get("model", pd.Series(dtype=str)).dropna().astype(str))
    )
    expected_files = set(manifest["file"].dropna().astype(str))

    rows: list[dict[str, object]] = []
    missing_by_model: dict[str, list[str]] = {}
    for model in models:
        raw_rows = raw_cache[raw_cache["model"].eq(model)].copy()
        transcript_rows = hyp[hyp["model"].eq(model)].copy()
        metric_rows = metrics[metrics["model"].eq(model)].copy()
        raw_files = {file_map.get(stem, f"{stem}.wav") for stem in raw_rows["file_stem"].astype(str)}
        missing_files = sorted(expected_files - raw_files)
        missing_by_model[model] = missing_files

        error_rows = 0
        if "error" in transcript_rows.columns:
            error_rows = int(transcript_rows["error"].fillna("").astype(str).str.strip().ne("").sum())

        scored_rows = 0
        if "wer" in metric_rows.columns:
            scored_rows = int(metric_rows["wer"].notna().sum())

        rows.append(
            {
                "model": model,
                "expected_files": len(expected_files),
                "raw_json": len(raw_rows),
                "transcript_rows": len(transcript_rows),
                "scored_rows": scored_rows,
                "error_rows": error_rows,
                "missing_raw": len(missing_files),
            }
        )

    return pd.DataFrame(rows), missing_by_model


def render_markdown(summary: pd.DataFrame, missing_by_model: dict[str, list[str]]) -> str:
    lines = ["# Benchmark Matrix", ""]
    if summary.empty:
        lines.append("No model coverage is available yet.")
        return "\n".join(lines) + "\n"

    lines.extend(["## Coverage summary", "", summary.to_markdown(index=False), "", "## Missing raw cache by model", ""])
    for model, missing_files in missing_by_model.items():
        lines.append(f"### {model}")
        if not missing_files:
            lines.append("- None")
        else:
            for file_name in missing_files[:10]:
                lines.append(f"- `{file_name}`")
            if len(missing_files) > 10:
                lines.append(f"- ... and {len(missing_files) - 10} more")
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Summarize benchmark coverage by model.")
    parser.add_argument("--transcripts-csv", default=None, help="Manifest path. Defaults to audio/transcripts.csv.")
    parser.add_argument("--hyp-csv", default=None, help="Transcript rows CSV. Defaults to results/transcripts.csv.")
    parser.add_argument("--metrics-csv", default=None, help="Metrics CSV. Defaults to results/metrics.csv.")
    parser.add_argument("--raw-dir", default=None, help="Raw cache directory. Defaults to results/raw.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Markdown output path.")
    args = parser.parse_args(argv)

    manifest_path = _resolve(args.transcripts_csv, DEFAULT_MANIFEST)
    hyp_csv = _resolve(args.hyp_csv, DEFAULT_HYP_CSV)
    metrics_csv = _resolve(args.metrics_csv, DEFAULT_METRICS_CSV)
    raw_dir = _resolve(args.raw_dir, DEFAULT_RAW_DIR)
    output_path = _resolve(args.output, DEFAULT_OUTPUT)

    if not manifest_path.exists():
        raise SystemExit(f"Missing manifest: {manifest_path}")

    summary, missing_by_model = build_summary(manifest_path, hyp_csv, metrics_csv, raw_dir)
    markdown = render_markdown(summary, missing_by_model)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
