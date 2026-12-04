#!/usr/bin/env python3
"""Classify reports in a folder as bugs, questions, or petitions for new features.

Each report is a text file (.md/.txt/...). For every report the project calls
the flint-1.1 LLM through an OpenAI-compatible endpoint (for example the one
provided by Ollama) and asks it to classify the report as:

- bug       - something is broken or incorrect
- question  - the report asks for information or clarification
- petition  - a request for a new feature or a change to existing behavior

After all reports are labelled, a CSV summary is written next to the reports.
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import sys
from pathlib import Path

from openai import OpenAI

REPORT_EXTENSIONS = {".md", ".txt", ".markdown", ".rst", ".log"}
DEFAULT_BASE_URL = "http://localhost:11434/v1"
DEFAULT_MODEL = "flint-1.1"
DEFAULT_OUTPUT_NAME = "report_summary.csv"
MAX_REPORT_CHARS = 12000

SYSTEM_PROMPT = (
    "You are a report classifier for an issue tracker. "
    "You receive a single report and must decide how it is categorized."
)


def _default_base_url() -> str:
    return os.environ.get("FLINT_BASE_URL", DEFAULT_BASE_URL)


def _default_model() -> str:
    return os.environ.get("FLINT_MODEL", DEFAULT_MODEL)


def create_client(base_url: str, api_key: str | None = None) -> OpenAI:
    kwargs: dict = {"base_url": base_url}
    if api_key:
        kwargs["api_key"] = api_key
    return OpenAI(**kwargs)


def collect_report_files(directory: Path) -> list[Path]:
    return sorted(
        p for p in directory.iterdir()
        if p.is_file() and p.suffix.lower() in REPORT_EXTENSIONS
    )


def read_report(path: Path) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    text = text.strip()
    if len(text) > MAX_REPORT_CHARS:
        text = text[:MAX_REPORT_CHARS] + "\n... [truncated]"
    return text


def classify_report(client: OpenAI, model: str, report_path: Path) -> str:
    report_text = read_report(report_path)
    prompt = (
        f'Report file: "{report_path.name}"\n\n'
        f"Report content:\n{report_text}\n\n"
        "Classify the report into exactly one of the following categories:\n"
        "- bug: the report describes something broken, incorrect, or malfunctioning\n"
        "- question: the report asks for information or clarification\n"
        "- petition: the report requests a new feature or a change to existing behavior\n"
        "Reply with only the category name, one of: bug, question, petition."
    )
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    content = (response.choices[0].message.content or "").strip()
    match = re.search(r"\b(bug|question|petition)\b", content.lower())
    if not match:
        raise ValueError(f"Could not parse category from LLM response: {content!r}")
    return match.group(1).lower()


def write_summary(output_path: Path, rows: list[tuple[str, str]]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["file", "category"])
        for row in rows:
            writer.writerow(row)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--reports-dir",
        default="reports",
        help="Folder containing the report files (default: reports)",
    )
    parser.add_argument(
        "--base-url",
        default=None,
        help="Base URL of the OpenAI-compatible endpoint (default: $FLINT_BASE_URL or http://localhost:11434/v1)",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Model name to use (default: $FLINT_MODEL or flint-1.1)",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Path of the CSV summary (default: <reports-dir>/report_summary.csv)",
    )
    args = parser.parse_args(argv)

    reports_dir = Path(args.reports_dir)
    if not reports_dir.is_dir():
        print(f"Error: reports directory not found: {reports_dir}", file=sys.stderr)
        return 1

    base_url = args.base_url or _default_base_url()
    model = args.model or _default_model()
    output_path = Path(args.output) if args.output else reports_dir / DEFAULT_OUTPUT_NAME

    try:
        client = create_client(base_url)
    except Exception as exc:
        print(f"Error: could not create LLM client: {exc}", file=sys.stderr)
        return 1

    report_files = collect_report_files(reports_dir)
    if not report_files:
        print(f"No report files found in {reports_dir}")
        return 0

    rows: list[tuple[str, str]] = []
    for path in report_files:
        try:
            category = classify_report(client, model, path)
        except Exception as exc:
            print(f"Warning: could not classify {path.name}: {exc}", file=sys.stderr)
            category = "unclassified"
        rows.append((path.name, category))
        print(f"{path.name}: {category}")

    write_summary(output_path, rows)
    print(f"Summary written to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())