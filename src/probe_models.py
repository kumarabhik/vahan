"""Run a quick multi-model probe on a small subset of audio files."""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from .run_benchmark import (
    ROOT,
    DEFAULT_RESULTS_RAW,
    load_deepgram_keywords,
    load_transcriber,
    resolve_results_raw_dir,
    resolve_transcripts_csv,
    run_one,
)

log = logging.getLogger(__name__)

DEFAULT_OUTPUT = ROOT / "results" / "probe_results.md"


def _preview(text: str, max_chars: int) -> str:
    compact = " ".join(str(text).split())
    if len(compact) <= max_chars:
        return compact
    return compact[: max_chars - 3].rstrip() + "..."


def _resolve_audio_path(audio_root: Path, file_name: str) -> Path:
    candidate = audio_root / file_name
    if candidate.exists():
        return candidate
    return ROOT / file_name


def render_markdown(df: pd.DataFrame) -> str:
    lines = ["# Probe Results", ""]
    if df.empty:
        lines.append("No probe rows were generated.")
        return "\n".join(lines) + "\n"
    lines.append(df.to_markdown(index=False))
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run a lightweight probe across one or more models.")
    parser.add_argument(
        "--models",
        default="deepgram,whisper",
        help="Comma-separated model keys such as deepgram,hf_whisper,whisper,indic_whisper,sarvam.",
    )
    parser.add_argument("--audio-root", default="audio/raw", help="Audio directory relative to repo root.")
    parser.add_argument(
        "--transcripts-csv",
        default=None,
        help="Optional alternate manifest path relative to repo root.",
    )
    parser.add_argument("--limit", type=int, default=3, help="Number of rows to probe.")
    parser.add_argument("--keywords", action="store_true", help="Enable Deepgram locality biasing.")
    parser.add_argument("--force", action="store_true", help="Ignore cache and probe live.")
    parser.add_argument("--preview-chars", type=int, default=80, help="Preview length for transcript snippets.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Markdown output path.")
    parser.add_argument(
        "--results-raw-dir",
        default=str(DEFAULT_RESULTS_RAW),
        help="Raw cache directory for probe reuse. Defaults to results/raw.",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    load_dotenv(ROOT / ".env", override=True)

    transcripts_csv = resolve_transcripts_csv(args.audio_root, args.transcripts_csv)
    if not transcripts_csv.exists():
        log.error("missing %s", transcripts_csv)
        return 1

    df = pd.read_csv(transcripts_csv).head(args.limit)
    audio_root = ROOT / args.audio_root
    results_raw_dir = resolve_results_raw_dir(args.results_raw_dir)
    deepgram_keywords = load_deepgram_keywords(transcripts_csv) if args.keywords else None
    model_names = [name.strip() for name in args.models.split(",") if name.strip()]

    rows: list[dict] = []
    for model_name in model_names:
        try:
            transcriber = load_transcriber(
                model_name,
                keywords=deepgram_keywords if model_name == "deepgram" else None,
            )
        except Exception as exc:
            rows.append(
                {
                    "model": model_name,
                    "file": "(load)",
                    "locality": "",
                    "latency_ms": "",
                    "detected_language": "",
                    "error": str(exc),
                    "preview": "",
                }
            )
            continue

        for _, row in df.iterrows():
            file_name = str(row["file"])
            audio_path = _resolve_audio_path(audio_root, file_name)
            if not audio_path.exists():
                rows.append(
                    {
                        "model": transcriber.name,
                        "file": file_name,
                        "locality": row.get("locality", ""),
                        "latency_ms": "",
                        "detected_language": "",
                        "error": f"missing audio: {audio_path}",
                        "preview": "",
                    }
                )
                continue

            result = run_one(transcriber, audio_path, results_raw_dir, force=args.force)
            rows.append(
                {
                    "model": transcriber.name,
                    "file": file_name,
                    "locality": row.get("locality", ""),
                    "latency_ms": f"{result.latency_ms:.1f}",
                    "detected_language": result.detected_language or "",
                    "error": result.error or "",
                    "preview": _preview(result.text, args.preview_chars),
                }
            )

    result_df = pd.DataFrame(rows)
    markdown = render_markdown(result_df)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
