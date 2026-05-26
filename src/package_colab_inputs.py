"""Package repo and audio inputs for the Colab fallback notebook."""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REPO_ZIP = ROOT / "results" / "colab_repo_bundle.zip"
DEFAULT_AUDIO_ZIP = ROOT / "results" / "audio_bundle.zip"
DEFAULT_AUDIO_ROOT = ROOT / "audio" / "raw"
DEFAULT_MANIFEST = ROOT / "audio" / "transcripts.csv"

REPO_ROOT_FILES = [
    ".env.example",
    "README.md",
    "agents.md",
    "design_doc.md",
    "prompts.md",
    "recording_plan.md",
    "report.md",
    "requirements.txt",
    "roadmap.md",
    "run.ps1",
    "system.md",
    "walkthrough.md",
]
REPO_ROOT_DIRS = [
    "src",
    "tests",
]
REPO_EXTRA_FILES = [
    "audio/transcripts.csv",
    "notebooks/colab_runner.ipynb",
]
SKIP_DIR_NAMES = {"__pycache__", ".ipynb_checkpoints"}
SKIP_SUFFIXES = {".pyc"}


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _iter_repo_paths() -> list[Path]:
    paths: list[Path] = []
    for relative in REPO_ROOT_FILES + REPO_EXTRA_FILES:
        path = ROOT / relative
        if path.exists():
            paths.append(path)
    for relative_dir in REPO_ROOT_DIRS:
        root_dir = ROOT / relative_dir
        if not root_dir.exists():
            continue
        for path in root_dir.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix in SKIP_SUFFIXES:
                continue
            if any(part in SKIP_DIR_NAMES for part in path.parts):
                continue
            paths.append(path)
    return sorted(set(paths))


def create_repo_bundle(output_path: Path) -> int:
    paths = _iter_repo_paths()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, arcname=path.relative_to(ROOT))
    return len(paths)


def create_audio_bundle(output_path: Path, audio_root: Path, manifest_path: Path) -> int:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    file_count = 0
    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        if manifest_path.exists():
            archive.write(manifest_path, arcname=manifest_path.relative_to(ROOT))
            file_count += 1
        if audio_root.exists():
            for path in sorted(audio_root.glob("*.wav")):
                archive.write(path, arcname=path.relative_to(ROOT))
                file_count += 1
    return file_count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create Colab upload bundles for the repo and audio files.")
    parser.add_argument(
        "--repo-zip",
        type=str,
        default=str(DEFAULT_REPO_ZIP),
        help="Output path for the repo bundle zip.",
    )
    parser.add_argument(
        "--audio-zip",
        type=str,
        default=str(DEFAULT_AUDIO_ZIP),
        help="Output path for the audio bundle zip.",
    )
    parser.add_argument(
        "--audio-root",
        type=str,
        default=str(DEFAULT_AUDIO_ROOT),
        help="Audio root to include in the audio bundle.",
    )
    parser.add_argument(
        "--transcripts-csv",
        type=str,
        default=str(DEFAULT_MANIFEST),
        help="Manifest to include in the audio bundle.",
    )
    parser.add_argument("--skip-repo", action="store_true", help="Skip the repo bundle.")
    parser.add_argument("--skip-audio", action="store_true", help="Skip the audio bundle.")
    args = parser.parse_args(argv)

    repo_zip = Path(args.repo_zip)
    audio_zip = Path(args.audio_zip)
    audio_root = Path(args.audio_root)
    manifest_path = Path(args.transcripts_csv)
    if not repo_zip.is_absolute():
        repo_zip = ROOT / repo_zip
    if not audio_zip.is_absolute():
        audio_zip = ROOT / audio_zip
    if not audio_root.is_absolute():
        audio_root = ROOT / audio_root
    if not manifest_path.is_absolute():
        manifest_path = ROOT / manifest_path

    lines = ["# Colab Bundles", ""]
    if not args.skip_repo:
        repo_count = create_repo_bundle(repo_zip)
        lines.append(f"- Repo bundle: `{_display_path(repo_zip)}` ({repo_count} files)")
    if not args.skip_audio:
        audio_count = create_audio_bundle(audio_zip, audio_root, manifest_path)
        lines.append(f"- Audio bundle: `{_display_path(audio_zip)}` ({audio_count} files)")
    lines.append("")

    summary = "\n".join(lines)
    sys.stdout.buffer.write(summary.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
