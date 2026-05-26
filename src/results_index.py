"""Inventory result bundles and their generated artifacts."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RESULTS_ROOT = ROOT / "results"
DEFAULT_CHARTS_ROOT = ROOT / "charts"
DEFAULT_OUTPUT = ROOT / "results" / "results_index.md"


def _yes_no(value: bool) -> str:
    return "yes" if value else "no"


def _count_rows(path: Path) -> int:
    if not path.exists():
        return 0
    return len(pd.read_csv(path))


def _count_models(path: Path) -> int:
    if not path.exists():
        return 0
    frame = pd.read_csv(path)
    if "model" not in frame.columns:
        return 0
    return int(frame["model"].dropna().astype(str).nunique())


def _bundle_chart_dir(charts_root: Path, bundle_name: str) -> Path:
    return charts_root if bundle_name == "main" else charts_root / bundle_name


def build_index(results_root: Path, charts_root: Path) -> pd.DataFrame:
    bundle_paths: list[tuple[str, Path]] = [("main", results_root)]
    children = sorted(results_root.iterdir()) if results_root.exists() else []
    for child in children:
        if child.is_dir() and child.name != "raw":
            bundle_paths.append((child.name, child))

    rows: list[dict[str, object]] = []
    for bundle_name, bundle_path in bundle_paths:
        raw_dir = results_root / "raw" if bundle_name == "main" else bundle_path / "raw"
        chart_dir = _bundle_chart_dir(charts_root, bundle_name)
        metrics_csv = bundle_path / "metrics.csv"
        transcripts_csv = bundle_path / "transcripts.csv"
        summary_md = bundle_path / "summary.md"
        failure_md = bundle_path / "failure_examples.md"
        recommendation_md = bundle_path / "recommendation.md"
        report_draft_md = bundle_path / "report_draft.md"
        walkthrough_draft_md = bundle_path / "walkthrough_draft.md"
        rows.append(
            {
                "bundle": bundle_name,
                "scored_rows": _count_rows(metrics_csv),
                "models": _count_models(metrics_csv),
                "transcripts_csv": _yes_no(transcripts_csv.exists()),
                "metrics_csv": _yes_no(metrics_csv.exists()),
                "summary_md": _yes_no(summary_md.exists()),
                "failure_md": _yes_no(failure_md.exists()),
                "recommendation_md": _yes_no(recommendation_md.exists()),
                "report_draft_md": _yes_no(report_draft_md.exists()),
                "walkthrough_draft_md": _yes_no(walkthrough_draft_md.exists()),
                "chart_pngs": len(list(chart_dir.glob("*.png"))) if chart_dir.exists() else 0,
                "raw_jsons": len(list(raw_dir.glob("*.json"))) if raw_dir.exists() else 0,
            }
        )
    return pd.DataFrame(rows)


def render_markdown(df: pd.DataFrame, results_root: Path, charts_root: Path) -> str:
    lines = [
        "# Results Index",
        "",
        f"- Results root: `{results_root}`",
        f"- Charts root: `{charts_root}`",
        f"- Bundles discovered: {len(df)}",
        "",
    ]
    if df.empty:
        lines.extend(["No result bundles were found.", ""])
        return "\n".join(lines)

    lines.extend(["## Bundle Table", "", df.to_markdown(index=False), ""])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Index result bundles and generated artifacts.")
    parser.add_argument(
        "--results-root",
        default=str(DEFAULT_RESULTS_ROOT),
        help="Results root directory. Defaults to results.",
    )
    parser.add_argument(
        "--charts-root",
        default=str(DEFAULT_CHARTS_ROOT),
        help="Charts root directory. Defaults to charts.",
    )
    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT),
        help="Markdown output path. Defaults to results/results_index.md.",
    )
    args = parser.parse_args(argv)

    results_root = Path(args.results_root)
    charts_root = Path(args.charts_root)
    output_path = Path(args.output)
    if not results_root.is_absolute():
        results_root = ROOT / results_root
    if not charts_root.is_absolute():
        charts_root = ROOT / charts_root
    if not output_path.is_absolute():
        output_path = ROOT / output_path

    if not results_root.exists():
        raise SystemExit(f"Missing results root: {results_root}")

    index_df = build_index(results_root, charts_root)
    markdown = render_markdown(index_df, results_root, charts_root)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
