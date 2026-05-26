"""Run a final submission-style checklist against the repo."""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "results" / "final_check.md"

CORE_PATHS = [
    ROOT / "README.md",
    ROOT / "report.md",
    ROOT / "walkthrough.md",
    ROOT / "audio" / "transcripts.csv",
    ROOT / "recording_setup.md",
]
CORE_CHARTS = [
    ROOT / "charts" / "wer_by_model.png",
    ROOT / "charts" / "locality_hit_by_model.png",
    ROOT / "charts" / "wer_by_condition.png",
    ROOT / "charts" / "locality_difficulty.png",
]
RESULT_ARTIFACTS = [
    ROOT / "results" / "recording_import_report.md",
    ROOT / "results" / "audio_qc.md",
    ROOT / "results" / "transcript_entry_sheet.md",
    ROOT / "results" / "transcript_entry_sheet.csv",
    ROOT / "results" / "language_review.md",
    ROOT / "results" / "listening_queue.md",
    ROOT / "results" / "listening_queue.m3u8",
    ROOT / "results" / "transcript_packets" / "index.md",
    ROOT / "results" / "transcripts.csv",
    ROOT / "results" / "metrics.csv",
    ROOT / "results" / "summary.md",
    ROOT / "results" / "failure_examples.md",
    ROOT / "results" / "recommendation.md",
    ROOT / "results" / "report_draft.md",
    ROOT / "results" / "walkthrough_draft.md",
    ROOT / "results" / "submission_bundle.zip",
    ROOT / "results" / "submission_bundle_manifest.md",
]
PLACEHOLDER_MARKERS = [
    "Fill ",
    "MODEL_X",
    "Insert `charts/",
    "Placeholder:",
]


def _record(message: str, items: list[str]) -> None:
    items.append(message)


def _git_env_tracked() -> bool:
    result = subprocess.run(
        ["git", "ls-files", "--error-unmatch", ".env"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0


def render_markdown(errors: list[str], warnings: list[str], checks: list[str]) -> str:
    lines = [
        "# Final Check",
        "",
        f"- Checks run: {len(checks)}",
        f"- Errors: {len(errors)}",
        f"- Warnings: {len(warnings)}",
        "",
        "## Checks",
        "",
    ]
    lines.extend(f"- {message}" for message in checks)
    lines.extend(["", "## Errors", ""])
    if errors:
        lines.extend(f"- {message}" for message in errors)
    else:
        lines.append("- None")
    lines.extend(["", "## Warnings", ""])
    if warnings:
        lines.extend(f"- {message}" for message in warnings)
    else:
        lines.append("- None")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run a final submission checklist.")
    parser.add_argument("--strict", action="store_true", help="Treat placeholders as errors instead of warnings.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Markdown output path.")
    parser.add_argument("--min-rows", type=int, default=20, help="Minimum expected manifest rows.")
    parser.add_argument("--min-audio-files", type=int, default=20, help="Minimum expected WAV files in audio/raw.")
    args = parser.parse_args(argv)

    checks: list[str] = []
    errors: list[str] = []
    warnings: list[str] = []

    for path in CORE_PATHS:
        _record(f"exists: {path.relative_to(ROOT)}", checks)
        if not path.exists():
            errors.append(f"missing required file: {path.relative_to(ROOT)}")

    manifest_path = ROOT / "audio" / "transcripts.csv"
    if manifest_path.exists():
        manifest = pd.read_csv(manifest_path)
        _record("loaded audio/transcripts.csv", checks)
        if len(manifest) < args.min_rows:
            errors.append(f"audio/transcripts.csv has only {len(manifest)} rows")
        empty_ground_truth = int(manifest["ground_truth_transcript"].fillna("").astype(str).str.strip().eq("").sum())
        if empty_ground_truth:
            warnings.append(f"{empty_ground_truth} rows still have empty ground_truth_transcript")

    audio_raw = ROOT / "audio" / "raw"
    if audio_raw.exists():
        wav_count = len(list(audio_raw.glob("*.wav")))
        _record(f"found {wav_count} WAV files in audio/raw", checks)
        if wav_count < args.min_audio_files:
            warnings.append(f"audio/raw contains only {wav_count} WAV files")

    for path in RESULT_ARTIFACTS:
        _record(f"artifact check: {path.relative_to(ROOT)}", checks)
        if not path.exists():
            warnings.append(f"missing result artifact: {path.relative_to(ROOT)}")

    for path in CORE_CHARTS:
        _record(f"chart check: {path.relative_to(ROOT)}", checks)
        if not path.exists():
            warnings.append(f"missing chart: {path.relative_to(ROOT)}")

    for doc_path in [ROOT / "report.md", ROOT / "walkthrough.md"]:
        if not doc_path.exists():
            continue
        text = doc_path.read_text(encoding="utf-8")
        for marker in PLACEHOLDER_MARKERS:
            if marker in text:
                message = f"{doc_path.relative_to(ROOT)} still contains placeholder marker: {marker!r}"
                if args.strict:
                    errors.append(message)
                else:
                    warnings.append(message)

    if _git_env_tracked():
        errors.append(".env is tracked by git")
    else:
        _record(".env is not tracked by git", checks)

    markdown = render_markdown(errors, warnings, checks)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    print(markdown)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
