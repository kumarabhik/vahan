"""Index external dataset bundles under audio/external/."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EXTERNAL_ROOT = ROOT / "audio" / "external"
DEFAULT_OUTPUT = ROOT / "results" / "external_dataset_index.md"


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def build_index(external_root: Path) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    if not external_root.exists():
        return pd.DataFrame(rows)

    for metadata_path in sorted(external_root.rglob("metadata.csv")):
        frame = pd.read_csv(metadata_path)
        bundle_root = metadata_path.parent
        wav_count = len(list(bundle_root.glob("*.wav")))
        rows.append(
            {
                "bundle": _display_path(bundle_root),
                "rows": len(frame),
                "wav_files": wav_count,
                "languages": ", ".join(sorted(frame.get("language", pd.Series(dtype=str)).dropna().astype(str).unique())),
                "conditions": ", ".join(sorted(frame.get("condition", pd.Series(dtype=str)).dropna().astype(str).unique())),
                "dataset": ", ".join(sorted(frame.get("dataset", pd.Series(dtype=str)).dropna().astype(str).unique()))
                if "dataset" in frame.columns
                else "",
                "metadata_csv": _display_path(metadata_path),
            }
        )
    return pd.DataFrame(rows)


def render_markdown(index_df: pd.DataFrame, external_root: Path) -> str:
    lines = [
        "# External Dataset Index",
        "",
        f"- External root: `{_display_path(external_root)}`",
        f"- Bundles found: {len(index_df)}",
        "",
    ]
    if index_df.empty:
        lines.extend(["No external dataset bundles were found.", ""])
        return "\n".join(lines)
    lines.extend(["## Bundles", "", index_df.to_markdown(index=False), ""])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Index external dataset bundles under audio/external.")
    parser.add_argument("--external-root", default=str(DEFAULT_EXTERNAL_ROOT), help="External dataset root path.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Markdown output path.")
    args = parser.parse_args(argv)

    external_root = Path(args.external_root)
    output_path = Path(args.output)
    if not external_root.is_absolute():
        external_root = ROOT / external_root
    if not output_path.is_absolute():
        output_path = ROOT / output_path

    index_df = build_index(external_root)
    markdown = render_markdown(index_df, external_root)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
