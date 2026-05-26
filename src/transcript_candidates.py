"""Build a per-file candidate transcript sheet from completed model outputs."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = ROOT / "audio" / "transcripts.csv"
DEFAULT_HYP_CSV = ROOT / "results" / "transcripts.csv"
DEFAULT_OUTPUT_MD = ROOT / "results" / "transcript_candidates.md"
DEFAULT_OUTPUT_CSV = ROOT / "results" / "transcript_candidates.csv"
DEFAULT_MODEL_ORDER = "hf_whisper_large_v3,whisper_large_v3,deepgram_nova_2"


def _resolve(path_arg: str, default_path: Path) -> Path:
    path = Path(path_arg)
    if path == Path(str(default_path)):
        return default_path
    return path if path.is_absolute() else ROOT / path


def _clean_text(value: object) -> str:
    if pd.isna(value):
        return ""
    return str(value).strip()


def _clean_scalar(value: object) -> object:
    if pd.isna(value):
        return ""
    return value


def load_rows(manifest_path: Path, hyp_csv: Path, model_order: list[str]) -> pd.DataFrame:
    manifest = pd.read_csv(manifest_path).copy()
    manifest["manifest_order"] = range(1, len(manifest) + 1)
    hypotheses = pd.read_csv(hyp_csv).copy()

    rows: list[dict[str, object]] = []
    for _, row in manifest.iterrows():
        file_name = str(row["file"])
        per_file = hypotheses[hypotheses["file"].astype(str).eq(file_name)].copy()
        model_map = {
            str(model_row["model"]): model_row
            for _, model_row in per_file.iterrows()
        }

        candidate_model = ""
        candidate_text = ""
        for model_name in model_order:
            model_row = model_map.get(model_name)
            if model_row is None:
                continue
            text = _clean_text(model_row.get("hypothesis", ""))
            error = _clean_text(model_row.get("error", ""))
            if text and not error:
                candidate_model = model_name
                candidate_text = text
                break

        merged_row: dict[str, object] = {
            "manifest_order": int(row["manifest_order"]),
            "file": file_name,
            "locality": row.get("locality", ""),
            "condition": row.get("condition", ""),
            "language": row.get("language", ""),
            "canonical_locality": row.get("ground_truth_locality_canonical", ""),
            "candidate_model": candidate_model,
            "candidate_transcript": candidate_text,
            "ground_truth_transcript": _clean_text(row.get("ground_truth_transcript", "")),
        }
        for model_name in model_order:
            model_row = model_map.get(model_name)
            merged_row[f"{model_name}__hypothesis"] = (
                _clean_text(model_row.get("hypothesis", "")) if model_row is not None else ""
            )
            merged_row[f"{model_name}__latency_ms"] = (
                _clean_scalar(model_row.get("latency_ms", "")) if model_row is not None else ""
            )
            merged_row[f"{model_name}__error"] = (
                _clean_text(model_row.get("error", "")) if model_row is not None else ""
            )
        rows.append(merged_row)

    return pd.DataFrame(rows)


def render_markdown(df: pd.DataFrame, manifest_path: Path, hyp_csv: Path, model_order: list[str]) -> str:
    lines = [
        "# Transcript Candidates",
        "",
        f"- Manifest: `{manifest_path}`",
        f"- Model outputs: `{hyp_csv}`",
        f"- Files covered: {len(df)}",
        f"- Preferred model order: {', '.join(model_order)}",
        "",
        "## How to use",
        "",
        "1. Use `candidate_transcript` as a starting point, not as the source of truth.",
        "2. Listen to the audio and confirm or correct the text manually.",
        "3. Copy the final confirmed text into `audio/transcripts.csv` yourself.",
        "",
        "## Candidate table",
        "",
    ]

    display_columns = [
        "manifest_order",
        "file",
        "locality",
        "condition",
        "language",
        "candidate_model",
        "candidate_transcript",
    ]
    for model_name in model_order:
        display_columns.append(f"{model_name}__hypothesis")
    lines.append(df[display_columns].to_markdown(index=False))
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create a transcript-candidate sheet from benchmark outputs.")
    parser.add_argument("--transcripts-csv", default=str(DEFAULT_MANIFEST), help="Ground-truth manifest path.")
    parser.add_argument("--hyp-csv", default=str(DEFAULT_HYP_CSV), help="Model output transcript CSV path.")
    parser.add_argument("--model-order", default=DEFAULT_MODEL_ORDER, help="Comma-separated preferred model order.")
    parser.add_argument("--output-md", default=str(DEFAULT_OUTPUT_MD), help="Markdown output path.")
    parser.add_argument("--output-csv", default=str(DEFAULT_OUTPUT_CSV), help="CSV output path.")
    args = parser.parse_args(argv)

    manifest_path = _resolve(args.transcripts_csv, DEFAULT_MANIFEST)
    hyp_csv = _resolve(args.hyp_csv, DEFAULT_HYP_CSV)
    output_md = _resolve(args.output_md, DEFAULT_OUTPUT_MD)
    output_csv = _resolve(args.output_csv, DEFAULT_OUTPUT_CSV)
    model_order = [value.strip() for value in args.model_order.split(",") if value.strip()]

    if not manifest_path.exists():
        raise SystemExit(f"Missing manifest: {manifest_path}")
    if not hyp_csv.exists():
        raise SystemExit(f"Missing transcript rows CSV: {hyp_csv}")

    df = load_rows(manifest_path, hyp_csv, model_order)
    markdown = render_markdown(df, manifest_path, hyp_csv, model_order)
    output_md.parent.mkdir(parents=True, exist_ok=True)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    output_md.write_text(markdown, encoding="utf-8")
    df.to_csv(output_csv, index=False)
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
