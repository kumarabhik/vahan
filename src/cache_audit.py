"""Audit cached raw JSON responses against transcript rows."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_HYP_CSV = ROOT / "results" / "transcripts.csv"
DEFAULT_RAW_DIR = ROOT / "results" / "raw"
DEFAULT_OUTPUT = ROOT / "results" / "cache_audit.md"


def _resolve(path_arg: str | None, default_path: Path) -> Path:
    if path_arg:
        path = Path(path_arg)
        return path if path.is_absolute() else ROOT / path
    return default_path


def expected_cache_path(raw_dir: Path, model: str, file_name: str) -> Path:
    return raw_dir / f"{model}__{Path(file_name).stem}.json"


def build_audit_frame(hyp_csv: Path, raw_dir: Path) -> tuple[pd.DataFrame, list[str]]:
    hyp = pd.read_csv(hyp_csv)
    rows: list[dict[str, object]] = []
    referenced_cache_paths: set[Path] = set()

    for _, row in hyp.iterrows():
        model = str(row["model"])
        file_name = str(row["file"])
        cache_path = expected_cache_path(raw_dir, model, file_name)
        referenced_cache_paths.add(cache_path)
        status = "ok"
        error_message = ""
        if not cache_path.exists():
            status = "missing-raw"
        else:
            try:
                raw = json.loads(cache_path.read_text(encoding="utf-8"))
                raw_error = raw.get("error")
                row_error = row.get("error")
                raw_error = raw_error if isinstance(raw_error, str) else ""
                row_error = row_error if isinstance(row_error, str) else ""
                error_value = (raw_error or row_error or "").strip()
                if error_value:
                    status = "error"
                    error_message = error_value
            except Exception as exc:
                status = "parse-error"
                error_message = str(exc)

        rows.append(
            {
                "model": model,
                "file": file_name,
                "status": status,
                "error": error_message,
            }
        )

    orphan_cache = []
    if raw_dir.exists():
        for path in sorted(raw_dir.glob("*.json")):
            if path not in referenced_cache_paths:
                try:
                    orphan_cache.append(str(path.relative_to(ROOT)))
                except ValueError:
                    orphan_cache.append(str(path))
    return pd.DataFrame(rows), orphan_cache


def render_markdown(audit_df: pd.DataFrame, orphan_cache: list[str]) -> str:
    counts = audit_df["status"].value_counts().to_dict() if not audit_df.empty else {}
    lines = [
        "# Cache Audit",
        "",
        f"- Transcript rows: {len(audit_df)}",
        f"- OK rows: {counts.get('ok', 0)}",
        f"- Missing raw rows: {counts.get('missing-raw', 0)}",
        f"- Error rows: {counts.get('error', 0)}",
        f"- Parse-error rows: {counts.get('parse-error', 0)}",
        f"- Orphan raw JSON files: {len(orphan_cache)}",
        "",
        "## Problem rows",
        "",
    ]

    problem_df = audit_df[audit_df["status"].ne("ok")].copy()
    if problem_df.empty:
        lines.append("- None")
    else:
        lines.append(problem_df.to_markdown(index=False))

    lines.extend(["", "## Orphan raw JSON files", ""])
    if orphan_cache:
        lines.extend(f"- `{path}`" for path in orphan_cache[:20])
        if len(orphan_cache) > 20:
            lines.append(f"- ... and {len(orphan_cache) - 20} more")
    else:
        lines.append("- None")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit raw JSON cache coverage against transcript rows.")
    parser.add_argument("--hyp-csv", default=None, help="Transcript rows CSV. Defaults to results/transcripts.csv.")
    parser.add_argument("--raw-dir", default=None, help="Raw cache directory. Defaults to results/raw.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Markdown output path.")
    args = parser.parse_args(argv)

    hyp_csv = _resolve(args.hyp_csv, DEFAULT_HYP_CSV)
    raw_dir = _resolve(args.raw_dir, DEFAULT_RAW_DIR)
    output_path = _resolve(args.output, DEFAULT_OUTPUT)
    if not hyp_csv.exists():
        raise SystemExit(f"Missing transcript rows CSV: {hyp_csv}")

    audit_df, orphan_cache = build_audit_frame(hyp_csv, raw_dir)
    markdown = render_markdown(audit_df, orphan_cache)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
