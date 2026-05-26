"""Generate a full transcript-entry worksheet without touching the manifest."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from .transcript_review import (
    DEFAULT_AUDIO_ROOT,
    DEFAULT_MANIFEST,
    DEFAULT_MAP_CSV,
    ROOT,
    build_entry_sheet_frame,
    build_review_frame,
    display_path,
    total_duration_seconds,
)

DEFAULT_OUTPUT_MD = ROOT / "results" / "transcript_entry_sheet.md"
DEFAULT_OUTPUT_CSV = ROOT / "results" / "transcript_entry_sheet.csv"


def render_markdown(
    export_df: pd.DataFrame,
    *,
    review_df: pd.DataFrame,
    manifest_path: Path,
    audio_root: Path,
    map_csv: Path,
    pending_only: bool,
) -> str:
    pending_rows = int(review_df["ground_truth_filled"].eq(False).sum())
    lines = [
        "# Transcript Entry Sheet",
        "",
        f"- Manifest: `{display_path(manifest_path)}`",
        f"- Audio root: `{display_path(audio_root)}`",
        f"- Import map: `{display_path(map_csv)}`",
        f"- Rows in sheet: {len(export_df)}",
        f"- Pending ground-truth rows: {pending_rows}",
        f"- Total audio duration: {total_duration_seconds(review_df):.1f} seconds",
        f"- Mode: {'pending-only' if pending_only else 'all rows'}",
        "",
        "## How to use",
        "",
        "1. Open `results/listening_queue.m3u8` or the per-batch packet files under `results/transcript_packets/`.",
        "2. Listen to each clip and write the exact spoken text into `heard_transcript` in the CSV worksheet.",
        "3. After you verify a row, copy that final text into `audio/transcripts.csv` manually.",
        "4. If the actual spoken language differs from the manifest, mark it in `needs_manifest_edit` and update the manifest manually.",
        "",
        "## Row Table",
        "",
        export_df[
            [
                "manifest_order",
                "batch",
                "file",
                "locality",
                "condition",
                "manifest_language",
                "source_order",
                "source_name",
                "duration_s",
                "audio_status",
                "audio_path",
                "import_notes",
            ]
        ].to_markdown(index=False),
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate a manual transcript-entry worksheet from the imported audio set.")
    parser.add_argument("--transcripts-csv", default=str(DEFAULT_MANIFEST), help="Manifest CSV path.")
    parser.add_argument("--audio-root", default=str(DEFAULT_AUDIO_ROOT), help="Audio root path.")
    parser.add_argument("--map-csv", default=str(DEFAULT_MAP_CSV), help="Recording import map CSV path.")
    parser.add_argument("--batch-size", type=int, default=10, help="Batch size used for worksheet grouping.")
    parser.add_argument("--pending-only", action="store_true", help="Only include rows with empty ground truth.")
    parser.add_argument("--output-md", default=str(DEFAULT_OUTPUT_MD), help="Markdown worksheet output path.")
    parser.add_argument("--output-csv", default=str(DEFAULT_OUTPUT_CSV), help="CSV worksheet output path.")
    args = parser.parse_args(argv)

    if args.batch_size <= 0:
        raise SystemExit("--batch-size must be positive.")

    manifest_path = Path(args.transcripts_csv)
    audio_root = Path(args.audio_root)
    map_csv = Path(args.map_csv)
    output_md = Path(args.output_md)
    output_csv = Path(args.output_csv)
    if not manifest_path.is_absolute():
        manifest_path = ROOT / manifest_path
    if not audio_root.is_absolute():
        audio_root = ROOT / audio_root
    if not map_csv.is_absolute():
        map_csv = ROOT / map_csv
    if not output_md.is_absolute():
        output_md = ROOT / output_md
    if not output_csv.is_absolute():
        output_csv = ROOT / output_csv

    if not manifest_path.exists():
        raise SystemExit(f"Missing manifest: {manifest_path}")
    if not audio_root.exists():
        raise SystemExit(f"Missing audio root: {audio_root}")

    review_df = build_review_frame(manifest_path, audio_root, map_csv)
    export_df = build_entry_sheet_frame(
        review_df,
        batch_size=args.batch_size,
        pending_only=args.pending_only,
    )
    markdown = render_markdown(
        export_df,
        review_df=review_df,
        manifest_path=manifest_path,
        audio_root=audio_root,
        map_csv=map_csv,
        pending_only=args.pending_only,
    )

    output_md.parent.mkdir(parents=True, exist_ok=True)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    output_md.write_text(markdown, encoding="utf-8")
    export_df.to_csv(output_csv, index=False)
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
