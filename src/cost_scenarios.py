"""Render public pricing scenarios for the report."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "results" / "cost_scenarios.md"

PRICING_ROWS = [
    {
        "provider": "Deepgram",
        "model": "Nova-3 Multilingual",
        "currency": "USD",
        "rate_per_hour": 0.552,
        "basis": "$0.0092/min",
        "source": "https://deepgram.com/pricing",
        "notes": "Pre-recorded multilingual pay-as-you-go public price.",
    },
    {
        "provider": "Sarvam",
        "model": "Speech to Text",
        "currency": "INR",
        "rate_per_hour": 30.0,
        "basis": "Rs 30/hr",
        "source": "https://docs.sarvam.ai/api-reference-docs/pricing",
        "notes": "Speech-to-text public rate shown in the API docs.",
    },
    {
        "provider": "Google Cloud",
        "model": "Speech-to-Text V2 Standard",
        "currency": "USD",
        "rate_per_hour": 0.96,
        "basis": "$0.016/min",
        "source": "https://cloud.google.com/speech-to-text/pricing",
        "notes": "Standard recognition models in the V2 pricing table.",
    },
    {
        "provider": "AssemblyAI",
        "model": "Universal-2",
        "currency": "USD",
        "rate_per_hour": 0.15,
        "basis": "$0.15/hr",
        "source": "https://www.assemblyai.com/pricing",
        "notes": "Pre-recorded Universal-2 pay-as-you-go price.",
    },
    {
        "provider": "OpenAI",
        "model": "whisper-1",
        "currency": "USD",
        "rate_per_hour": 0.36,
        "basis": "$0.006/min",
        "source": "https://developers.openai.com/api/docs/models/whisper-1",
        "notes": "Published per-minute transcription price.",
    },
]


def build_table(hours_per_day: float, days_per_month: int, usd_inr: float | None) -> pd.DataFrame:
    frame = pd.DataFrame(PRICING_ROWS).copy()
    frame["hours_per_day"] = hours_per_day
    frame["days_per_month"] = days_per_month
    frame["monthly_cost_native"] = (frame["rate_per_hour"] * hours_per_day * days_per_month).round(2)
    if usd_inr is not None:
        frame["monthly_cost_inr"] = frame.apply(
            lambda row: round(
                row["monthly_cost_native"] * usd_inr if row["currency"] == "USD" else row["monthly_cost_native"],
                2,
            ),
            axis=1,
        )
    return frame


def render_markdown(frame: pd.DataFrame, hours_per_day: float, days_per_month: int, usd_inr: float | None) -> str:
    lines = [
        "# Cost Scenarios",
        "",
        f"- Scenario: {hours_per_day:g} audio-hours/day for {days_per_month} days/month",
        f"- USD to INR conversion applied: {usd_inr:.4f}" if usd_inr is not None else "- USD to INR conversion applied: no",
        "",
        frame[
            [
                "provider",
                "model",
                "currency",
                "basis",
                "rate_per_hour",
                "monthly_cost_native",
                *([ "monthly_cost_inr"] if "monthly_cost_inr" in frame.columns else []),
                "notes",
            ]
        ].to_markdown(index=False),
        "",
        "## Sources",
        "",
    ]
    for _, row in frame.iterrows():
        lines.append(f"- `{row['provider']} / {row['model']}`: {row['source']}")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render public pricing scenarios for ASR providers.")
    parser.add_argument("--hours-per-day", type=float, default=100.0, help="Audio hours processed per day.")
    parser.add_argument("--days-per-month", type=int, default=30, help="Days per month in the scenario.")
    parser.add_argument(
        "--usd-inr",
        type=float,
        default=None,
        help="Optional USD to INR conversion rate for cross-currency monthly estimates.",
    )
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Markdown output path.")
    args = parser.parse_args(argv)

    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = ROOT / output_path

    frame = build_table(args.hours_per_day, args.days_per_month, args.usd_inr)
    markdown = render_markdown(frame, args.hours_per_day, args.days_per_month, args.usd_inr)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
