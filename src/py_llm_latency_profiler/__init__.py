"""Analyze LLM call logs: time to first token, tokens per second and tail latency.

The library parses three synthetic log formats, reports p50, p95 and p99 percentiles per provider
and model, and flags regressions of a current log against a baseline. It uses only the standard
library; every limit applied to untrusted input is documented in :class:`Limits`.
"""

from __future__ import annotations

from .errors import (
    ConfigError,
    InsufficientDataError,
    LimitExceededError,
    LogParseError,
    LogReadError,
    ProfilerError,
)
from .limits import DEFAULT_LIMITS, Limits
from .loader import load_log
from .models import Alert, CallRecord, GroupStats, Percentiles, Report
from .parsers import LogFormat, parse_log
from .regression import DEFAULT_TOLERANCE, compare_reports
from .render import render_json, render_markdown
from .stats import nearest_rank, summarize

__version__ = "0.1.0"

__all__ = [
    "DEFAULT_LIMITS",
    "DEFAULT_TOLERANCE",
    "Alert",
    "CallRecord",
    "ConfigError",
    "GroupStats",
    "InsufficientDataError",
    "LimitExceededError",
    "Limits",
    "LogFormat",
    "LogParseError",
    "LogReadError",
    "Percentiles",
    "ProfilerError",
    "Report",
    "__version__",
    "compare_reports",
    "load_log",
    "nearest_rank",
    "parse_log",
    "render_json",
    "render_markdown",
    "summarize",
]
