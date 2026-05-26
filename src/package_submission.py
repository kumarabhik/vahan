"""Package the repo deliverables into a submission zip."""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT_ZIP = ROOT / "results" / "submission_bundle.zip"
DEFAULT_MANIFEST_OUTPUT = ROOT / "results" / "submission_bundle_manifest.md"

STATIC_FILES = [
    ".env.example",
    "README.md",
    "agents.md",
    "design_doc.md",
    "prompts.md",
    "recording_plan.md",
    "recording_setup.md",
    "report.md",
    "requirements.txt",
    "roadmap.md",
    "run.ps1",
    "system.md",
    "walkthrough.md",
]


def _resolve(path_str: str) -> Path:
    path = Path(path_str)
    return ROOT / path if not path.is_absolute() else path


def collect_files(
    audio_root: Path,
    transcripts_csv: Path,
    results_dir: Path,
    charts_dir: Path,
    include_external: bool,
    include_raw_cache: bool,
) -> tuple[list[Path], list[str]]:
    files: list[Path] = []
    missing: list[str] = []

    for relative in STATIC_FILES:
        path = ROOT / relative
        if path.exists():
            files.append(path)
        else:
            missing.append(relative)

    if transcripts_csv.exists():
        files.append(transcripts_csv)
    else:
        missing.append(str(transcripts_csv.relative_to(ROOT)))

    if audio_root.exists():
        files.extend(sorted(audio_root.glob("*.wav")))
    else:
        missing.append(str(audio_root.relative_to(ROOT)))

    if include_external:
        external_root = ROOT / "audio" / "external"
        if external_root.exists():
            files.extend(path for path in sorted(external_root.rglob("*")) if path.is_file())

    src_dir = ROOT / "src"
    tests_dir = ROOT / "tests"
    notebooks_dir = ROOT / "notebooks"
    if src_dir.exists():
        files.extend(sorted(src_dir.rglob("*.py")))
    if tests_dir.exists():
        files.extend(sorted(tests_dir.rglob("*.py")))
    if notebooks_dir.exists():
        files.extend(sorted(notebooks_dir.glob("*.ipynb")))

    if results_dir.exists():
        for path in sorted(results_dir.rglob("*")):
            if not path.is_file():
                continue
            if path.suffix in {".zip"}:
                continue
            if not include_raw_cache and path.parent.name == "raw":
                continue
            files.append(path)
    else:
        missing.append(str(results_dir.relative_to(ROOT)))

    if charts_dir.exists():
        files.extend(sorted(charts_dir.rglob("*.png")))
    else:
        missing.append(str(charts_dir.relative_to(ROOT)))

    unique_files = sorted({path.resolve() for path in files if path.exists()})
    return unique_files, missing


def render_manifest(
    files: list[Path],
    missing: list[str],
    output_zip: Path,
    include_external: bool,
    include_raw_cache: bool,
) -> str:
    lines = [
        "# Submission Bundle Manifest",
        "",
        f"- Output zip: `{output_zip}`",
        f"- Files included: {len(files)}",
        f"- Included external datasets: {'yes' if include_external else 'no'}",
        f"- Included raw cache JSON: {'yes' if include_raw_cache else 'no'}",
        "",
        "## Included Files",
        "",
    ]
    lines.extend(f"- `{path.relative_to(ROOT)}`" for path in files)
    lines.extend(["", "## Missing Optional Files", ""])
    if missing:
        lines.extend(f"- `{item}`" for item in missing)
    else:
        lines.append("- None")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Zip the current repo deliverables for submission.")
    parser.add_argument("--audio-root", default="audio/raw", help="Audio root to include. Defaults to audio/raw.")
    parser.add_argument(
        "--transcripts-csv",
        default="audio/transcripts.csv",
        help="Manifest CSV to include. Defaults to audio/transcripts.csv.",
    )
    parser.add_argument("--results-dir", default="results", help="Results directory to include. Defaults to results.")
    parser.add_argument("--charts-dir", default="charts", help="Charts directory to include. Defaults to charts.")
    parser.add_argument("--output-zip", default=str(DEFAULT_OUTPUT_ZIP), help="Zip output path.")
    parser.add_argument(
        "--manifest-output",
        default=str(DEFAULT_MANIFEST_OUTPUT),
        help="Markdown manifest output path.",
    )
    parser.add_argument(
        "--include-external",
        action="store_true",
        help="Include files under audio/external in the zip.",
    )
    parser.add_argument(
        "--include-raw-cache",
        action="store_true",
        help="Include results/raw JSON files in the zip.",
    )
    args = parser.parse_args(argv)

    audio_root = _resolve(args.audio_root)
    transcripts_csv = _resolve(args.transcripts_csv)
    results_dir = _resolve(args.results_dir)
    charts_dir = _resolve(args.charts_dir)
    output_zip = _resolve(args.output_zip)
    manifest_output = _resolve(args.manifest_output)

    files, missing = collect_files(
        audio_root,
        transcripts_csv,
        results_dir,
        charts_dir,
        include_external=args.include_external,
        include_raw_cache=args.include_raw_cache,
    )

    output_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_zip, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, arcname=str(path.relative_to(ROOT)))

    markdown = render_manifest(
        files,
        missing,
        output_zip,
        include_external=args.include_external,
        include_raw_cache=args.include_raw_cache,
    )
    manifest_output.parent.mkdir(parents=True, exist_ok=True)
    manifest_output.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
