"""Command-line interface: ``python -m py_llm_latency_profiler analyze LOG``.

Exit codes: ``0`` on success with no regression, ``1`` when the baseline comparison finds a
regression, and ``2`` for usage errors and unreadable or empty input.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Final

from .errors import InsufficientDataError, ProfilerError
from .loader import load_log
from .models import Alert, Report
from .parsers import LogFormat
from .regression import DEFAULT_TOLERANCE, compare_reports
from .render import render_json, render_markdown
from .stats import summarize

__all__ = ["EXIT_OK", "EXIT_REGRESSION", "EXIT_USAGE", "build_parser", "main"]

EXIT_OK: Final = 0
EXIT_REGRESSION: Final = 1
EXIT_USAGE: Final = 2

_FORMATS: Final = tuple(member.value for member in LogFormat)
_OUTPUTS: Final = ("markdown", "json")


def build_parser() -> argparse.ArgumentParser:
    """Return the argument parser of the ``py_llm_latency_profiler`` command."""
    parser = argparse.ArgumentParser(
        prog="py_llm_latency_profiler",
        description="Report LLM call latency per provider and model, and detect regressions.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    analyze = commands.add_parser("analyze", help="analyze a call log")
    analyze.add_argument("log", type=Path, help="call log to analyze")
    analyze.add_argument(
        "--format",
        dest="log_format",
        choices=_FORMATS,
        default=LogFormat.GENERIC.value,
        help="format of the call log (default: generic)",
    )
    analyze.add_argument(
        "--baseline", type=Path, default=None, help="baseline call log to compare with"
    )
    analyze.add_argument(
        "--baseline-format",
        choices=_FORMATS,
        default=None,
        help="format of the baseline log (default: the --format value)",
    )
    analyze.add_argument(
        "--tolerance",
        type=float,
        default=DEFAULT_TOLERANCE,
        help="allowed relative change before an alert, for example 0.1 for 10 percent",
    )
    analyze.add_argument(
        "--output", choices=_OUTPUTS, default="markdown", help="report format (default: markdown)"
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line and return the process exit code.

    Args:
        argv: Arguments without the program name; ``None`` reads ``sys.argv``.

    Returns:
        ``EXIT_OK``, ``EXIT_REGRESSION`` or ``EXIT_USAGE``. Argument parsing errors exit with
        code 2 through argparse.
    """
    args = build_parser().parse_args(argv)
    try:
        return _analyze(args)
    except ProfilerError as exc:
        print(f"error [{exc.code}]: {exc.message}", file=sys.stderr)
        return EXIT_USAGE


def _analyze(args: argparse.Namespace) -> int:
    current = _summarize_file(args.log, args.log_format, "log")
    alerts: tuple[Alert, ...] | None = None
    if args.baseline is not None:
        baseline_format = args.baseline_format or args.log_format
        baseline = _summarize_file(args.baseline, baseline_format, "baseline")
        alerts = compare_reports(current, baseline, tolerance=args.tolerance)
    if args.output == "json":
        text = render_json(current, alerts)
    else:
        text = render_markdown(current, alerts)
    sys.stdout.write(text)
    return EXIT_REGRESSION if alerts else EXIT_OK


def _summarize_file(path: Path, fmt: str, label: str) -> Report:
    report = summarize(load_log(path, fmt))
    if not report.groups:
        raise InsufficientDataError(f"no call records found in the {label}")
    return report
