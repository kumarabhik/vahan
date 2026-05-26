"""Generate per-batch transcript review packets for manual listening."""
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
)

DEFAULT_OUTPUT_DIR = ROOT / "results" / "transcript_packets"


def cleanup_stale_batch_files(output_dir: Path, active_batches: list[int]) -> None:
    expected = {
        name
        for batch_number in active_batches
        for name in (f"batch_{batch_number}.md", f"batch_{batch_number}.csv")
    }
    for path in output_dir.glob("batch_*.*"):
        if path.name not in expected:
            path.unlink()


def _render_row_packet(row: pd.Series) -> list[str]:
    source_order = row["source_order"]
    source_label = f"{int(source_order)} - {row['source_name']}" if pd.notna(source_order) else "n/a"
    lines = [
        f"### {int(row['manifest_order']):02d}. {row['file']}",
        "",
        f"- Locality: {row['locality']}",
        f"- Condition: {row['condition']}",
        f"- Manifest language: {row['manifest_language']}",
        f"- Source clip: {source_label}",
        f"- Duration: {row['duration_s']} seconds",
        f"- Audio path: `{row['audio_path']}`",
        f"- Canonical locality: {row['canonical_locality']}",
        f"- Current ground truth: `{row['current_ground_truth']}`",
        f"- Import notes: {row['import_notes'] or 'none'}",
        "- Heard transcript:",
        "- Language confirmed:",
        "- Manifest edits needed:",
        "- Notes:",
        "",
    ]
    return lines


def render_batch_markdown(
    batch_df: pd.DataFrame,
    *,
    batch_number: int,
    manifest_path: Path,
    audio_root: Path,
) -> str:
    lines = [
        f"# Transcript Packet - Batch {batch_number}",
        "",
        f"- Manifest: `{display_path(manifest_path)}`",
        f"- Audio root: `{display_path(audio_root)}`",
        f"- Rows in packet: {len(batch_df)}",
        "",
        "Use this packet while listening, then copy the verified text into `audio/transcripts.csv` manually.",
        "",
    ]
    for _, row in batch_df.iterrows():
        lines.extend(_render_row_packet(row))
    return "\n".join(lines)


def render_index(rows: list[dict[str, object]], output_dir: Path, manifest_path: Path, audio_root: Path) -> str:
    lines = [
        "# Transcript Packets",
        "",
        f"- Manifest: `{display_path(manifest_path)}`",
        f"- Audio root: `{display_path(audio_root)}`",
        f"- Output dir: `{display_path(output_dir)}`",
        "",
    ]
    if not rows:
        lines.append("- No packet files generated.")
        lines.append("")
        return "\n".join(lines)

    for row in rows:
        lines.append(
            f"- Batch {row['batch']}: `{row['markdown_path']}` and `{row['csv_path']}` ({row['rows']} rows)"
        )
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate per-batch transcript review packet files.")
    parser.add_argument("--transcripts-csv", default=str(DEFAULT_MANIFEST), help="Manifest CSV path.")
    parser.add_argument("--audio-root", default=str(DEFAULT_AUDIO_ROOT), help="Audio root path.")
    parser.add_argument("--map-csv", default=str(DEFAULT_MAP_CSV), help="Recording import map CSV path.")
    parser.add_argument("--batch-size", type=int, default=10, help="Rows per packet batch.")
    parser.add_argument("--batch", type=int, default=None, help="Optional single batch to emit.")
    parser.add_argument("--pending-only", action="store_true", help="Only include rows with empty ground truth.")
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR), help="Packet output directory.")
    args = parser.parse_args(argv)

    if args.batch_size <= 0:
        raise SystemExit("--batch-size must be positive.")

    manifest_path = Path(args.transcripts_csv)
    audio_root = Path(args.audio_root)
    map_csv = Path(args.map_csv)
    output_dir = Path(args.output_dir)
    if not manifest_path.is_absolute():
        manifest_path = ROOT / manifest_path
    if not audio_root.is_absolute():
        audio_root = ROOT / audio_root
    if not map_csv.is_absolute():
        map_csv = ROOT / map_csv
    if not output_dir.is_absolute():
        output_dir = ROOT / output_dir

    review_df = build_review_frame(manifest_path, audio_root, map_csv)
    export_df = build_entry_sheet_frame(
        review_df,
        batch_size=args.batch_size,
        pending_only=args.pending_only,
    )
    batches = sorted(export_df["batch"].dropna().astype(int).unique().tolist())
    if args.batch is not None:
        if args.batch not in batches:
            raise SystemExit(f"Batch {args.batch} is out of range.")
        batches = [args.batch]

    output_dir.mkdir(parents=True, exist_ok=True)
    if args.batch is None:
        cleanup_stale_batch_files(output_dir, batches)
    index_rows: list[dict[str, object]] = []
    for batch_number in batches:
        batch_df = export_df.loc[export_df["batch"] == batch_number].copy().reset_index(drop=True)
        markdown = render_batch_markdown(
            batch_df,
            batch_number=batch_number,
            manifest_path=manifest_path,
            audio_root=audio_root,
        )
        markdown_path = output_dir / f"batch_{batch_number}.md"
        csv_path = output_dir / f"batch_{batch_number}.csv"
        markdown_path.write_text(markdown, encoding="utf-8")
        batch_df.to_csv(csv_path, index=False)
        index_rows.append(
            {
                "batch": batch_number,
                "rows": len(batch_df),
                "markdown_path": display_path(markdown_path),
                "csv_path": display_path(csv_path),
            }
        )

    index_markdown = render_index(index_rows, output_dir, manifest_path, audio_root)
    (output_dir / "index.md").write_text(index_markdown, encoding="utf-8")
    sys.stdout.buffer.write(index_markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
