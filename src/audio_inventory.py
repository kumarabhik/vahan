"""Summarize recording progress from the manifest and local WAV files."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = ROOT / "audio" / "transcripts.csv"
DEFAULT_AUDIO_ROOT = ROOT / "audio" / "raw"
DEFAULT_OUTPUT = ROOT / "results" / "audio_inventory.md"


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _resolve_audio_path(audio_root: Path, file_name: str) -> Path:
    candidate = audio_root / file_name
    if candidate.exists():
        return candidate
    return ROOT / file_name


def build_inventory_frame(manifest_path: Path, audio_root: Path) -> pd.DataFrame:
    manifest = pd.read_csv(manifest_path).copy()
    manifest["audio_exists"] = manifest["file"].astype(str).apply(
        lambda value: _resolve_audio_path(audio_root, value).exists()
    )
    manifest["ground_truth_filled"] = (
        manifest["ground_truth_transcript"].fillna("").astype(str).str.strip().ne("")
    )
    manifest["canonical_filled"] = (
        manifest["ground_truth_locality_canonical"].fillna("").astype(str).str.strip().ne("")
    )
    return manifest


def build_summary_tables(df: pd.DataFrame, audio_root: Path) -> dict[str, object]:
    listed_files = set(df["file"].astype(str))
    wav_files = sorted(path.name for path in audio_root.glob("*.wav")) if audio_root.exists() else []
    orphans = [name for name in wav_files if name not in listed_files]

    by_condition = (
        df.groupby("condition", dropna=False)
        .agg(
            rows=("file", "count"),
            recorded=("audio_exists", "sum"),
            ground_truth=("ground_truth_filled", "sum"),
        )
        .reset_index()
    )
    by_language = (
        df.groupby("language", dropna=False)
        .agg(
            rows=("file", "count"),
            recorded=("audio_exists", "sum"),
            ground_truth=("ground_truth_filled", "sum"),
        )
        .reset_index()
    )
    pending_audio = df.loc[~df["audio_exists"], ["file", "locality", "condition", "language"]].reset_index(
        drop=True
    )
    pending_ground_truth = df.loc[
        df["audio_exists"] & ~df["ground_truth_filled"],
        ["file", "locality", "condition", "language"],
    ].reset_index(drop=True)
    ready_rows = int((df["audio_exists"] & df["ground_truth_filled"]).sum())

    return {
        "wav_files": wav_files,
        "orphans": orphans,
        "by_condition": by_condition,
        "by_language": by_language,
        "pending_audio": pending_audio,
        "pending_ground_truth": pending_ground_truth,
        "ready_rows": ready_rows,
    }


def render_markdown(
    df: pd.DataFrame,
    summary_tables: dict[str, object],
    manifest_path: Path,
    audio_root: Path,
    top_pending: int,
) -> str:
    by_condition = summary_tables["by_condition"]
    by_language = summary_tables["by_language"]
    pending_audio = summary_tables["pending_audio"]
    pending_ground_truth = summary_tables["pending_ground_truth"]
    wav_files = summary_tables["wav_files"]
    orphans = summary_tables["orphans"]

    lines = [
        "# Audio Inventory",
        "",
        f"- Manifest: `{_display_path(manifest_path)}`",
        f"- Audio root: `{_display_path(audio_root)}`",
        f"- Planned rows: {len(df)}",
        f"- WAV files found: {len(wav_files)}",
        f"- Rows with audio present: {int(df['audio_exists'].sum())}",
        f"- Rows with ground truth filled: {int(df['ground_truth_filled'].sum())}",
        f"- Rows fully ready for scoring: {summary_tables['ready_rows']}",
        f"- Orphan WAV files: {len(orphans)}",
        "",
        "## By condition",
        "",
        by_condition.to_markdown(index=False),
        "",
        "## By language",
        "",
        by_language.to_markdown(index=False),
        "",
        "## Next files to record",
        "",
    ]

    if pending_audio.empty:
        lines.append("- None")
    else:
        lines.append(pending_audio.head(top_pending).to_markdown(index=False))

    lines.extend(["", "## Recorded but still missing ground truth", ""])
    if pending_ground_truth.empty:
        lines.append("- None")
    else:
        lines.append(pending_ground_truth.head(top_pending).to_markdown(index=False))

    lines.extend(["", "## Orphan WAV files", ""])
    if not orphans:
        lines.append("- None")
    else:
        lines.extend(f"- `{name}`" for name in orphans[:top_pending])
        if len(orphans) > top_pending:
            lines.append(f"- ... and {len(orphans) - top_pending} more")

    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Summarize manifest and recording progress.")
    parser.add_argument(
        "--transcripts-csv",
        type=str,
        default=str(DEFAULT_MANIFEST),
        help="Manifest path. Defaults to audio/transcripts.csv.",
    )
    parser.add_argument(
        "--audio-root",
        type=str,
        default=str(DEFAULT_AUDIO_ROOT),
        help="Audio root directory. Defaults to audio/raw.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=str(DEFAULT_OUTPUT),
        help="Markdown output path. Defaults to results/audio_inventory.md.",
    )
    parser.add_argument(
        "--top-pending",
        type=int,
        default=10,
        help="Maximum number of pending rows to show in each section.",
    )
    args = parser.parse_args(argv)

    manifest_path = Path(args.transcripts_csv)
    audio_root = Path(args.audio_root)
    if not manifest_path.is_absolute():
        manifest_path = ROOT / manifest_path
    if not audio_root.is_absolute():
        audio_root = ROOT / audio_root

    if not manifest_path.exists():
        raise SystemExit(f"Missing manifest: {manifest_path}")
    if not audio_root.exists():
        raise SystemExit(f"Missing audio root: {audio_root}")

    inventory = build_inventory_frame(manifest_path, audio_root)
    summary_tables = build_summary_tables(inventory, audio_root)
    markdown = render_markdown(inventory, summary_tables, manifest_path, audio_root, args.top_pending)

    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = ROOT / output_path
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
