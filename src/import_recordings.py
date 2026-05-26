"""Import and transcode raw phone recordings into benchmark WAV files."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import pandas as pd
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MAP_CSV = ROOT / "audio" / "recording_import_map.csv"
DEFAULT_OUTPUT_DIR = ROOT / "audio" / "raw"
DEFAULT_REPORT = ROOT / "results" / "recording_import_report.md"

REQUIRED_COLUMNS = {"source_order", "source_name", "target_file", "status", "notes"}
USE_STATUSES = {"use"}
SKIP_STATUSES = {"skip_duplicate", "skip_unused"}


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def load_map(map_csv: Path) -> pd.DataFrame:
    frame = pd.read_csv(map_csv)
    missing = REQUIRED_COLUMNS - set(frame.columns)
    if missing:
        raise SystemExit(f"Map CSV missing columns: {sorted(missing)}")
    frame = frame.sort_values("source_order").reset_index(drop=True)
    unknown = set(frame["status"].astype(str)) - (USE_STATUSES | SKIP_STATUSES)
    if unknown:
        raise SystemExit(f"Map CSV contains unsupported statuses: {sorted(unknown)}")
    used = frame[frame["status"].astype(str).isin(USE_STATUSES)].copy()
    duplicate_targets = used[used.duplicated(subset=["target_file"], keep=False)]
    if not duplicate_targets.empty:
        duplicates = sorted(duplicate_targets["target_file"].astype(str).unique())
        raise SystemExit(f"Map CSV has duplicate target_file entries among active rows: {duplicates}")
    return frame


def convert_with_ffmpeg(
    source_path: Path,
    output_path: Path,
    *,
    ffmpeg_bin: str,
    force: bool,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        ffmpeg_bin,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y" if force else "-n",
        "-i",
        str(source_path),
        "-ac",
        "1",
        "-ar",
        "16000",
        "-c:a",
        "pcm_s16le",
        str(output_path),
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        stderr = result.stderr.strip() or result.stdout.strip() or "unknown ffmpeg error"
        raise RuntimeError(f"ffmpeg failed for {source_path.name}: {stderr}")


def build_report_rows(
    mapping: pd.DataFrame,
    *,
    source_dir: Path,
    output_dir: Path,
    ffmpeg_bin: str,
    force: bool,
) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for _, row in mapping.iterrows():
        source_path = source_dir / str(row["source_name"])
        target_file = str(row["target_file"])
        output_path = output_dir / target_file
        status = str(row["status"])
        import_state = "skipped"
        error_message = ""
        duration_s: float | None = None
        sample_rate: int | None = None
        channels: int | None = None

        if status in USE_STATUSES:
            if not source_path.exists():
                import_state = "missing_source"
                error_message = f"Source file not found: {source_path}"
            else:
                try:
                    convert_with_ffmpeg(source_path, output_path, ffmpeg_bin=ffmpeg_bin, force=force)
                    info = sf.info(str(output_path))
                    duration_s = round(info.frames / info.samplerate, 3) if info.samplerate else None
                    sample_rate = info.samplerate
                    channels = info.channels
                    import_state = "imported"
                except Exception as exc:  # pragma: no cover - explicit report path
                    import_state = "failed"
                    error_message = str(exc)

        rows.append(
            {
                "source_order": int(row["source_order"]),
                "source_name": str(row["source_name"]),
                "target_file": target_file,
                "status": status,
                "import_state": import_state,
                "duration_s": duration_s,
                "sample_rate": sample_rate,
                "channels": channels,
                "notes": str(row["notes"]) if pd.notna(row["notes"]) else "",
                "error": error_message,
            }
        )
    return pd.DataFrame(rows)


def render_markdown(report_df: pd.DataFrame, source_dir: Path, output_dir: Path, map_csv: Path) -> str:
    imported = int(report_df["import_state"].eq("imported").sum())
    skipped = int(report_df["import_state"].eq("skipped").sum())
    failed = int(report_df["import_state"].eq("failed").sum())
    missing_source = int(report_df["import_state"].eq("missing_source").sum())
    lines = [
        "# Recording Import Report",
        "",
        f"- Map CSV: `{_display_path(map_csv)}`",
        f"- Source dir: `{_display_path(source_dir)}`",
        f"- Output dir: `{_display_path(output_dir)}`",
        f"- Imported WAV files: {imported}",
        f"- Skipped rows: {skipped}",
        f"- Missing sources: {missing_source}",
        f"- Failed conversions: {failed}",
        "",
        report_df.to_markdown(index=False),
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Import and transcode the raw phone recordings into benchmark WAV files.")
    parser.add_argument("--map-csv", default=str(DEFAULT_MAP_CSV), help="Recording import map CSV path.")
    parser.add_argument(
        "--source-dir",
        required=True,
        help="Directory containing the raw phone recordings such as Recording.m4a and Recording (n).m4a.",
    )
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR), help="Destination WAV directory.")
    parser.add_argument("--ffmpeg-bin", default="ffmpeg", help="ffmpeg binary to use for conversion.")
    parser.add_argument("--force", action="store_true", help="Overwrite existing WAV outputs.")
    parser.add_argument("--report", default=str(DEFAULT_REPORT), help="Markdown report output path.")
    args = parser.parse_args(argv)

    map_csv = Path(args.map_csv)
    source_dir = Path(args.source_dir)
    output_dir = Path(args.output_dir)
    report_path = Path(args.report)
    if not map_csv.is_absolute():
        map_csv = ROOT / map_csv
    if not output_dir.is_absolute():
        output_dir = ROOT / output_dir
    if not report_path.is_absolute():
        report_path = ROOT / report_path

    if not map_csv.exists():
        raise SystemExit(f"Missing map CSV: {map_csv}")
    if not source_dir.exists():
        raise SystemExit(f"Missing source directory: {source_dir}")

    mapping = load_map(map_csv)
    report_df = build_report_rows(
        mapping,
        source_dir=source_dir,
        output_dir=output_dir,
        ffmpeg_bin=args.ffmpeg_bin,
        force=args.force,
    )
    markdown = render_markdown(report_df, source_dir, output_dir, map_csv)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))

    failed_rows = report_df["import_state"].isin(["failed", "missing_source"]).sum()
    return 1 if failed_rows else 0


if __name__ == "__main__":
    raise SystemExit(main())
