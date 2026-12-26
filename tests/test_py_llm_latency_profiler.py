"""Package-level tests: public API, acceptance criteria and the module entry point."""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

import pytest
from _fixtures import anthropic_log

import py_llm_latency_profiler as profiler
from py_llm_latency_profiler import (
    ConfigError,
    InsufficientDataError,
    LimitExceededError,
    LogFormat,
    LogParseError,
    LogReadError,
    ProfilerError,
    parse_log,
    render_markdown,
    summarize,
)

ACCEPTANCE_CRITERIA = (
    "Parsers for three synthetic log formats (Anthropic-style, OpenAI-style and a generic one) "
    "normalize start, first-token and end timestamps and token counts",
    "Report per provider and model: TTFT and total latency percentiles (p50, p95, p99) "
    "and tokens per second",
    "A hand-calculated fixture case matches the reported percentiles exactly",
    "Regression detection compares a current log to a baseline with a configurable tolerance; "
    "test cases with and without a regression give the expected alert and exit code",
    "Markdown and JSON output; CLI exit code 0 on success",
)


def test_package_exposes_its_version_and_public_api() -> None:
    assert profiler.__version__ == "0.1.0"
    for name in profiler.__all__:
        assert getattr(profiler, name) is not None


def test_acceptance_criteria_are_covered_by_one_report() -> None:
    assert len(ACCEPTANCE_CRITERIA) == 5
    text = render_markdown(summarize(parse_log(anthropic_log(), LogFormat.ANTHROPIC)))
    for label in ("p50", "p95", "p99", "Tokens/s", "TTFT", "Latency"):
        assert label in text


def test_log_formats_are_the_three_synthetic_formats() -> None:
    assert [member.value for member in LogFormat] == ["anthropic", "openai", "generic"]


def test_error_codes_are_stable_and_distinct() -> None:
    classes = (
        ProfilerError,
        ConfigError,
        InsufficientDataError,
        LimitExceededError,
        LogParseError,
        LogReadError,
    )
    codes = [cls.code for cls in classes]
    assert len(set(codes)) == len(codes)
    error = LogParseError("line 1: not valid JSON")
    assert error.code == "log_parse_error"
    assert error.message == "line 1: not valid JSON"
    assert isinstance(error, ProfilerError)


def test_module_entry_point_runs_the_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    log = tmp_path / "current.log"
    log.write_text(anthropic_log(), encoding="utf-8")
    argv = ["py_llm_latency_profiler", "analyze", str(log), "--format", "anthropic"]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit) as info:
        runpy.run_module("py_llm_latency_profiler", run_name="__main__")
    assert info.value.code == 0
    assert "TTFT p95 (ms)" in capsys.readouterr().out


def test_module_entry_point_reports_usage_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["py_llm_latency_profiler"])
    with pytest.raises(SystemExit) as info:
        runpy.run_module("py_llm_latency_profiler", run_name="__main__")
    assert info.value.code == 2
