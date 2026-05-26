"""Create a report-friendly QC summary for imported WAV files."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = ROOT / "audio" / "transcripts.csv"
DEFAULT_AUDIO_ROOT = ROOT / "audio" / "raw"
DEFAULT_OUTPUT = ROOT / "results" / "audio_qc.md"


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def inspect_audio(manifest_path: Path, audio_root: Path) -> pd.DataFrame:
    manifest = pd.read_csv(manifest_path).copy()
    rows: list[dict[str, object]] = []
    for _, row in manifest.iterrows():
        file_name = str(row["file"])
        audio_path = audio_root / file_name
        status = "ok"
        duration_s: float | None = None
        sample_rate: int | None = None
        channels: int | None = None
        if not audio_path.exists():
            status = "missing"
        else:
            info = sf.info(str(audio_path))
            duration_s = round(info.frames / info.samplerate, 3) if info.samplerate else None
            sample_rate = info.samplerate
            channels = info.channels
            if info.samplerate != 16000:
                status = "wrong_sr"
            elif info.channels != 1:
                status = "wrong_channels"
            elif duration_s is not None and duration_s < 0.5:
                status = "too_short"
            elif duration_s is not None and duration_s > 20.0:
                status = "too_long"

        rows.append(
            {
                "file": file_name,
                "locality": row.get("locality", ""),
                "condition": row.get("condition", ""),
                "language": row.get("language", ""),
                "status": status,
                "duration_s": duration_s,
                "sample_rate": sample_rate,
                "channels": channels,
            }
        )
    return pd.DataFrame(rows)


def render_markdown(qc_df: pd.DataFrame, manifest_path: Path, audio_root: Path) -> str:
    status_summary = qc_df.groupby("status").size().reset_index(name="rows").sort_values("status")
    problem_rows = qc_df[qc_df["status"] != "ok"].copy()
    lines = [
        "# Audio QC",
        "",
        f"- Manifest: `{_display_path(manifest_path)}`",
        f"- Audio root: `{_display_path(audio_root)}`",
        f"- Rows inspected: {len(qc_df)}",
        "",
        "## Status Summary",
        "",
        status_summary.to_markdown(index=False),
        "",
        "## Problem Rows",
        "",
    ]
    if problem_rows.empty:
        lines.append("- None")
    else:
        lines.append(problem_rows.to_markdown(index=False))
    lines.extend(["", "## Duration Table", "", qc_df.to_markdown(index=False), ""])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect imported WAV files and summarize obvious audio issues.")
    parser.add_argument("--transcripts-csv", default=str(DEFAULT_MANIFEST), help="Manifest CSV path.")
    parser.add_argument("--audio-root", default=str(DEFAULT_AUDIO_ROOT), help="Audio root path.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Markdown output path.")
    args = parser.parse_args(argv)

    manifest_path = Path(args.transcripts_csv)
    audio_root = Path(args.audio_root)
    output_path = Path(args.output)
    if not manifest_path.is_absolute():
        manifest_path = ROOT / manifest_path
    if not audio_root.is_absolute():
        audio_root = ROOT / audio_root
    if not output_path.is_absolute():
        output_path = ROOT / output_path

    if not manifest_path.exists():
        raise SystemExit(f"Missing manifest: {manifest_path}")
    if not audio_root.exists():
        raise SystemExit(f"Missing audio root: {audio_root}")

    qc_df = inspect_audio(manifest_path, audio_root)
    markdown = render_markdown(qc_df, manifest_path, audio_root)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
