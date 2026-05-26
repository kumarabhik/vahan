"""Generate report visuals from a metrics CSV."""
from __future__ import annotations

import argparse
import logging
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
METRICS_CSV = ROOT / "results" / "metrics.csv"
CHARTS_DIR = ROOT / "charts"
BASELINE_MODEL_SUBSTR = "deepgram"


def _highlight_baseline(ax: plt.Axes, model_order: list[str]) -> None:
    labels = ax.get_xticklabels()
    for index, model_name in enumerate(model_order):
        if BASELINE_MODEL_SUBSTR in model_name and index < len(labels):
            labels[index].set_fontweight("bold")
            labels[index].set_color("crimson")


def _save_figure(fig: plt.Figure, output_path: Path) -> None:
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)
    log.info("wrote %s", output_path)


def chart_wer_by_model(df: pd.DataFrame, output_dir: Path) -> None:
    summary = df.groupby("model")["wer"].mean().sort_values()
    fig, ax = plt.subplots(figsize=(8, 5))
    summary.plot.bar(ax=ax, color="steelblue")
    ax.set_ylabel("Mean WER (lower is better)")
    ax.set_title("WER by model")
    _highlight_baseline(ax, list(summary.index))
    for index, value in enumerate(summary.values):
        ax.text(index, value + 0.01, f"{value:.2f}", ha="center", fontsize=9)
    _save_figure(fig, output_dir / "wer_by_model.png")


def chart_locality_hit_by_model(df: pd.DataFrame, output_dir: Path) -> None:
    summary = (
        df.groupby("model")
        .agg(hit=("hit", "mean"), fuzzy=("fuzzy_hit", "mean"), phonetic=("phonetic_hit", "mean"))
        .sort_values("hit", ascending=False)
    )
    fig, ax = plt.subplots(figsize=(9, 5))
    summary.plot.bar(ax=ax)
    ax.set_ylabel("Hit rate (higher is better)")
    ax.set_title("Locality recognition - exact / fuzzy / phonetic")
    ax.set_ylim(0, 1.05)
    ax.legend(loc="upper right")
    _highlight_baseline(ax, list(summary.index))
    _save_figure(fig, output_dir / "locality_hit_by_model.png")


def chart_wer_by_condition(df: pd.DataFrame, output_dir: Path) -> None:
    pivot = df.pivot_table(index="model", columns="condition", values="wer", aggfunc="mean")
    fig, ax = plt.subplots(figsize=(9, 4 + 0.4 * len(pivot)))
    sns.heatmap(pivot, annot=True, fmt=".2f", cmap="RdYlGn_r", ax=ax, cbar_kws={"label": "WER"})
    ax.set_title("WER by model x condition")
    _save_figure(fig, output_dir / "wer_by_condition.png")


def chart_locality_difficulty(df: pd.DataFrame, output_dir: Path) -> None:
    locality_df = df.dropna(subset=["locality"]).copy()
    locality_df["locality"] = locality_df["locality"].astype(str).str.strip()
    locality_df = locality_df[locality_df["locality"] != ""]
    if locality_df.empty:
        log.warning("skipping locality_difficulty.png because there are no populated locality values")
        return

    per_locality = locality_df.groupby("locality")["hit"].mean().sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(9, max(5, 0.3 * len(per_locality))))
    per_locality.plot.barh(ax=ax, color="indianred")
    ax.set_xlabel("Average locality hit rate across models")
    ax.set_title("Locality difficulty (lower = harder)")
    ax.set_xlim(0, 1.05)
    _save_figure(fig, output_dir / "locality_difficulty.png")


def chart_latency_by_model(df: pd.DataFrame, output_dir: Path) -> None:
    summary = df.groupby("model")["latency_ms"].mean().sort_values()
    fig, ax = plt.subplots(figsize=(8, 5))
    summary.plot.bar(ax=ax, color="darkseagreen")
    ax.set_ylabel("Average latency (ms)")
    ax.set_title("Latency by model")
    _highlight_baseline(ax, list(summary.index))
    for index, value in enumerate(summary.values):
        ax.text(index, value + 5, f"{value:.0f}", ha="center", fontsize=9)
    _save_figure(fig, output_dir / "latency_by_model.png")


def chart_wer_by_language(df: pd.DataFrame, output_dir: Path) -> None:
    pivot = df.pivot_table(index="language", columns="model", values="wer", aggfunc="mean")
    fig, ax = plt.subplots(figsize=(9, 4 + 0.3 * len(pivot)))
    sns.heatmap(pivot, annot=True, fmt=".2f", cmap="Blues", ax=ax, cbar_kws={"label": "WER"})
    ax.set_title("WER by language x model")
    _save_figure(fig, output_dir / "wer_by_language.png")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate report charts from a metrics CSV.")
    parser.add_argument(
        "--metrics-csv",
        type=str,
        default=None,
        help="Alternate metrics CSV relative to repo root. Defaults to results/metrics.csv.",
    )
    parser.add_argument(
        "--charts-dir",
        type=str,
        default=None,
        help="Alternate charts output directory relative to repo root. Defaults to charts/.",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    metrics_csv = ROOT / args.metrics_csv if args.metrics_csv else METRICS_CSV
    charts_dir = ROOT / args.charts_dir if args.charts_dir else CHARTS_DIR

    if not metrics_csv.exists():
        log.error("missing %s - run evaluate first", metrics_csv)
        return 1

    df = pd.read_csv(metrics_csv)
    scored = df.dropna(subset=["wer"]).copy()
    if scored.empty:
        log.error("metrics CSV has no scored rows")
        return 1

    charts_dir.mkdir(parents=True, exist_ok=True)
    chart_wer_by_model(scored, charts_dir)
    chart_locality_hit_by_model(scored, charts_dir)
    chart_wer_by_condition(scored, charts_dir)
    chart_locality_difficulty(scored, charts_dir)
    chart_latency_by_model(scored, charts_dir)
    chart_wer_by_language(scored, charts_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
