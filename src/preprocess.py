"""Audio preprocessing - generate 8 kHz mu-law-degraded copies for phone-style audio."""
from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
PHONE_SR = 8000
_MU = 255.0


def _resample_linear(x: np.ndarray, src_sr: int, dst_sr: int) -> np.ndarray:
    if src_sr == dst_sr:
        return x
    duration = len(x) / src_sr
    n_dst = int(round(duration * dst_sr))
    t_src = np.linspace(0, duration, num=len(x), endpoint=False)
    t_dst = np.linspace(0, duration, num=n_dst, endpoint=False)
    return np.interp(t_dst, t_src, x).astype(np.float32)


def _mulaw_roundtrip(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, -1.0, 1.0)
    compressed = np.sign(x) * np.log1p(_MU * np.abs(x)) / np.log1p(_MU)
    quantized = np.round(compressed * 127.0) / 127.0
    expanded = np.sign(quantized) * (1.0 / _MU) * (np.power(1.0 + _MU, np.abs(quantized)) - 1.0)
    return expanded.astype(np.float32)


def make_phone_version(src: Path, dst: Path) -> None:
    audio, sr = sf.read(str(src), dtype="float32", always_2d=False)
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    audio = _resample_linear(audio, sr, PHONE_SR)
    audio = _mulaw_roundtrip(audio)
    dst.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(dst), audio, PHONE_SR, subtype="PCM_16")
    log.info("wrote %s", dst)


def load_manifest_file_names(transcripts_csv: Path, condition_only: str | None) -> list[str]:
    manifest = pd.read_csv(transcripts_csv)
    if condition_only:
        manifest = manifest[manifest["condition"].fillna("").astype(str).eq(condition_only)].copy()
    return manifest["file"].dropna().astype(str).tolist()


def batch_make_phone_versions(
    src_dir: Path,
    dst_dir: Path,
    *,
    file_names: list[str] | None = None,
    overwrite: bool = False,
) -> int:
    target_names = set(file_names) if file_names is not None else None
    count = 0
    for src in sorted(src_dir.glob("*.wav")):
        if target_names is not None and src.name not in target_names:
            continue
        dst = dst_dir / src.name
        if dst.exists() and not overwrite:
            continue
        make_phone_version(src, dst)
        count += 1
    return count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate degraded phone-style WAV copies.")
    parser.add_argument("--src-dir", default="audio/raw", help="Source WAV directory relative to repo root.")
    parser.add_argument("--dst-dir", default="audio/phone", help="Destination WAV directory relative to repo root.")
    parser.add_argument(
        "--transcripts-csv",
        default=None,
        help="Optional manifest path used to filter filenames by condition.",
    )
    parser.add_argument(
        "--condition-only",
        default=None,
        help="Optional condition filter when using --transcripts-csv, e.g. phone.",
    )
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing degraded WAV files.")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    src_dir = ROOT / args.src_dir
    dst_dir = ROOT / args.dst_dir

    file_names: list[str] | None = None
    if args.transcripts_csv:
        manifest_path = ROOT / args.transcripts_csv
        if not manifest_path.exists():
            raise SystemExit(f"Missing manifest: {manifest_path}")
        file_names = load_manifest_file_names(manifest_path, args.condition_only)

    n = batch_make_phone_versions(src_dir, dst_dir, file_names=file_names, overwrite=args.overwrite)
    log.info("generated %d phone copies", n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
