"""Tests for the command-line interface and its exit codes."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from _fixtures import SLOWER_FIRST_TOKEN_TIMINGS, anthropic_log, openai_log

from py_llm_latency_profiler.cli import (
    EXIT_OK,
    EXIT_REGRESSION,
    EXIT_USAGE,
    build_parser,
    main,
)
from py_llm_latency_profiler.regression import DEFAULT_TOLERANCE


def _write(tmp_path: Path, name: str, text: str) -> str:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_success_exits_zero_with_markdown_report(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = _write(tmp_path, "current.log", anthropic_log())
    assert main(["analyze", log, "--format", "anthropic"]) == EXIT_OK
    out = capsys.readouterr().out
    assert "TTFT p95 (ms)" in out
    assert "| anthropic | claude-synthetic-1 | 4 | 200.000 | 400.000 | 400.000 " in out
    assert "Regressions" not in out


def test_json_report_on_success(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    log = _write(tmp_path, "current.log", anthropic_log())
    argv = ["analyze", log, "--format", "anthropic", "--output", "json"]
    assert main(argv) == EXIT_OK
    payload = json.loads(capsys.readouterr().out)
    assert payload["calls"] == 4
    assert payload["groups"][0]["total_latency_ms"] == {
        "p50": 1500.0,
        "p95": 2500.0,
        "p99": 2500.0,
    }
    assert "regressions" not in payload


def test_regression_exits_one_and_names_the_metric(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    baseline = _write(tmp_path, "baseline.log", anthropic_log())
    current = _write(tmp_path, "current.log", anthropic_log(SLOWER_FIRST_TOKEN_TIMINGS))
    code = main(["analyze", current, "--format", "anthropic", "--baseline", baseline])
    assert code == EXIT_REGRESSION
    out = capsys.readouterr().out
    assert "| anthropic | claude-synthetic-1 | ttft_p95_ms | 400.000 | 600.000 | +50.0% |" in out


def test_regression_is_reported_in_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    baseline = _write(tmp_path, "baseline.log", anthropic_log())
    current = _write(tmp_path, "current.log", anthropic_log(SLOWER_FIRST_TOKEN_TIMINGS))
    argv = ["analyze", current, "--format", "anthropic", "--baseline", baseline]
    code = main([*argv, "--output", "json"])
    assert code == EXIT_REGRESSION
    payload = json.loads(capsys.readouterr().out)
    assert payload["regressions"][0]["metric"] == "ttft_p95_ms"


def test_identical_baseline_exits_zero(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    baseline = _write(tmp_path, "baseline.log", anthropic_log())
    current = _write(tmp_path, "current.log", anthropic_log())
    code = main(["analyze", current, "--format", "anthropic", "--baseline", baseline])
    assert code == EXIT_OK
    assert "No regressions detected." in capsys.readouterr().out


def test_tolerance_can_absorb_the_regression(tmp_path: Path) -> None:
    baseline = _write(tmp_path, "baseline.log", anthropic_log())
    current = _write(tmp_path, "current.log", anthropic_log(SLOWER_FIRST_TOKEN_TIMINGS))
    argv = ["analyze", current, "--format", "anthropic", "--baseline", baseline]
    assert main([*argv, "--tolerance", "0.6"]) == EXIT_OK


def test_baseline_can_use_a_different_format(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    current = _write(tmp_path, "current.log", openai_log())
    baseline = _write(tmp_path, "baseline.log", anthropic_log())
    code = main(
        [
            "analyze",
            current,
            "--format",
            "openai",
            "--baseline",
            baseline,
            "--baseline-format",
            "anthropic",
        ]
    )
    assert code == EXIT_OK
    assert "No regressions detected." in capsys.readouterr().out


def test_missing_log_is_a_usage_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["analyze", str(tmp_path / "missing.log")]) == EXIT_USAGE
    assert "log_read_error" in capsys.readouterr().err


def test_empty_log_is_a_usage_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    empty = _write(tmp_path, "empty.log", "")
    assert main(["analyze", empty]) == EXIT_USAGE
    assert "insufficient_data" in capsys.readouterr().err


def test_empty_baseline_is_a_usage_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = _write(tmp_path, "current.log", anthropic_log())
    empty = _write(tmp_path, "baseline.log", "")
    code = main(["analyze", log, "--format", "anthropic", "--baseline", empty])
    assert code == EXIT_USAGE
    assert "no call records found in the baseline" in capsys.readouterr().err


def test_invalid_tolerance_is_a_usage_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = _write(tmp_path, "current.log", anthropic_log())
    argv = ["analyze", log, "--format", "anthropic", "--baseline", log, "--tolerance=-1"]
    assert main(argv) == EXIT_USAGE
    assert "invalid_config" in capsys.readouterr().err


def test_missing_command_exits_with_argparse_code() -> None:
    with pytest.raises(SystemExit) as info:
        main([])
    assert info.value.code == 2


def test_parser_defaults_match_the_documented_values() -> None:
    args = build_parser().parse_args(["analyze", "run.log"])
    assert args.log_format == "generic"
    assert args.tolerance == DEFAULT_TOLERANCE
    assert args.output == "markdown"
    assert args.baseline is None
