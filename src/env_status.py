"""Report whether local environment variables and heavy dependencies are ready."""
from __future__ import annotations

import argparse
import importlib.util
import os
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "results" / "env_status.md"

ENV_ROWS = [
    ("DEEPGRAM_API_KEY", True, "Required for the baseline API run."),
    ("SARVAM_API_KEY", True, "Required for the Sarvam comparison run."),
    ("GOOGLE_APPLICATION_CREDENTIALS", False, "Only needed for the Google stretch path."),
    ("HF_TOKEN", False, "Only needed for hosted Hugging Face inference or gated Hub models."),
]
MODULE_ROWS = [
    ("faster_whisper", True, "Local Whisper inference"),
    ("transformers", True, "Indic/open-model loading"),
    ("deepgram", True, "Deepgram SDK v3"),
    ("datasets", False, "Rebuild the FLEURS external subset"),
]


def _module_present(module_name: str) -> bool:
    return importlib.util.find_spec(module_name) is not None


def build_tables() -> tuple[pd.DataFrame, pd.DataFrame]:
    env_frame = pd.DataFrame(
        [
            {
                "name": name,
                "required": required,
                "status": "present" if bool((os.environ.get(name) or "").strip()) else "missing",
                "notes": notes,
            }
            for name, required, notes in ENV_ROWS
        ]
    )
    module_frame = pd.DataFrame(
        [
            {
                "module": module_name,
                "required": required,
                "status": "present" if _module_present(module_name) else "missing",
                "notes": notes,
            }
            for module_name, required, notes in MODULE_ROWS
        ]
    )
    return env_frame, module_frame


def render_markdown(env_frame: pd.DataFrame, module_frame: pd.DataFrame) -> str:
    env_path = ROOT / ".env"
    lines = [
        "# Environment Status",
        "",
        f"- Python executable: `{sys.executable}`",
        f"- `.env` file present: {'yes' if env_path.exists() else 'no'}",
        "",
        "## Environment variables",
        "",
        env_frame.to_markdown(index=False),
        "",
        "## Python modules",
        "",
        module_frame.to_markdown(index=False),
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check API-key and dependency readiness.")
    parser.add_argument(
        "--output",
        type=str,
        default=str(DEFAULT_OUTPUT),
        help="Markdown output path. Defaults to results/env_status.md.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit non-zero if any required environment variable or module is missing.",
    )
    args = parser.parse_args(argv)

    load_dotenv(ROOT / ".env", override=True)
    env_frame, module_frame = build_tables()
    markdown = render_markdown(env_frame, module_frame)

    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = ROOT / output_path
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    sys.stdout.buffer.write(markdown.encode("utf-8", errors="replace"))

    required_env_missing = env_frame.loc[env_frame["required"] & env_frame["status"].eq("missing")]
    required_modules_missing = module_frame.loc[module_frame["required"] & module_frame["status"].eq("missing")]
    if args.strict and (not required_env_missing.empty or not required_modules_missing.empty):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
