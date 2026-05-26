"""Generate an ordered listening playlist for the imported benchmark WAV files."""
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
    build_review_frame,
    display_path,
    playlist_path,
    total_duration_seconds,
)

DEFAULT_OUTPUT_MD = ROOT / "results" / "listening_queue.md"
DEFAULT_PLAYLIST = ROOT / "results" / "listening_queue.m3u8"


def render_playlist(review_df: pd.DataFrame, audio_root: Path, playlist_output: Path) -> str:
    lines = ["#EXTM3U"]
    for _, row in review_df.iterrows():
        duration_s = row.get("duration_s")
        duration_value = int(round(float(duration_s))) if pd.notna(duration_s) else -1
        label = (
            f"{int(row['manifest_order']):02d} {row['locality']} "
            f"[{row['condition']}/{row['language']}]"
        )
        lines.append(f"#EXTINF:{duration_value},{label}")
        lines.append(playlist_path(playlist_output, audio_root / str(row["file"])))
    lines.append("")
    return "\n".join(lines)


def render_markdown(
    review_df: pd.DataFrame,
    manifest_path: Path,
    audio_root: Path,
    playlist_output: Path,
    batch: int | None,
) -> str:
    lines = [
        "# Listening Queue",
        "",
        f"- Manifest: `{display_path(manifest_path)}`",
        f"- Audio root: `{display_path(audio_root)}`",
        f"- Playlist: `{display_path(playlist_output)}`",
        f"- Rows in queue: {len(review_df)}",
        f"- Total duration: {total_duration_seconds(review_df):.1f} seconds",
        f"- Batch filter: {batch if batch is not None else 'all'}",
        "",
        review_df[
            [
                "manifest_order",
                "batch",
                "file",
                "locality",
                "condition",
                "language",
                "source_order",
                "source_name",
                "duration_s",
            ]
        ].to_markdown(index=False),
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate an ordered listening playlist for manual transcript review.")
    parser.add_argument("--transcripts-csv", default=str(DEFAULT_MANIFEST), help="Manifest CSV path.")
    parser.add_argument("--audio-root", default=str(DEFAULT_AUDIO_ROOT), help="Audio root path.")
    parser.add_argument("--map-csv", default=str(DEFAULT_MAP_CSV), help="Recording import map CSV path.")
    parser.add_argument("--batch-size", type=int, default=10, help="Batch size used for queue grouping.")
    parser.add_argument("--batch", type=int, default=None, help="Optional batch number to export.")
    parser.add_argument("--output-md", default=str(DEFAULT_OUTPUT_MD), help="Markdown queue output path.")
    parser.add_argument("--playlist", default=str(DEFAULT_PLAYLIST), help="Playlist output path.")
    args = parser.parse_args(argv)

    if args.batch_size <= 0:
        raise SystemExit("--batch-size must be positive.")

    manifest_path = Path(args.transcripts_csv)
    audio_root = Path(args.audio_root)
    map_csv = Path(args.map_csv)
    output_md = Path(args.output_md)
    playlist_output = Path(args.playlist)
    if not manifest_path.is_absolute():
        manifest_path = ROOT / manifest_path
    if not audio_root.is_absolute():
        audio_root = ROOT / audio_root
    if not map_csv.is_absolute():
        map_csv = ROOT / map_csv
    if not output_md.is_absolute():
        output_md = ROOT / output_md
    if not playlist_output.is_absolute():
        playlist_output = ROOT / playlist_output

    review_df = build_review_frame(manifest_path, audio_root, map_csv)
    review_df["batch"] = ((review_df.index // args.batch_size) + 1).astype(int)
    if args.batch is not None:
        if args.batch not in set(review_df["batch"].astype(int)):
            raise SystemExit(f"Batch {args.batch} is out of range.")
        review_df = review_df.loc[review_df["batch"] == args.batch].copy()

    review_df = review_df.loc[review_df["audio_exists"]].reset_index(drop=True)
    playlist_text = render_playlist(review_df, audio_root, playlist_output)
    markdown = render_markdown(review_df, manifest_path, audio_root, playlist_output, args.batch)

    output_md.parent.mkdir(parents=True, exist_ok=True)
    playlist_output.parent.mkdir(parents=True, exist_ok=True)
    output_md.write_text(markdown, encoding="utf-8")
    playlist_output.write_text(playlist_text, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
