"""Tests for statistics, regression detection and report rendering."""

from __future__ import annotations

import json
import math
from datetime import datetime, timedelta, timezone

import pytest
from _fixtures import SLOWER_FIRST_TOKEN_TIMINGS, anthropic_log

from py_llm_latency_profiler import (
    Alert,
    CallRecord,
    ConfigError,
    InsufficientDataError,
    LogFormat,
    Percentiles,
    Report,
    compare_reports,
    nearest_rank,
    parse_log,
    render_json,
    render_markdown,
    summarize,
)
from py_llm_latency_profiler.regression import (
    MAX_TOLERANCE,
    METRIC_TOKENS_PER_SECOND,
    METRIC_TOTAL_LATENCY_P95,
    METRIC_TTFT_P95,
)

BASE = datetime(2024, 5, 1, 10, 0, 0, tzinfo=timezone.utc)


def make_record(
    *,
    provider: str = "anthropic",
    model: str = "model-a",
    start_ms: int = 0,
    ttft_ms: int = 100,
    total_ms: int = 1000,
    input_tokens: int = 10,
    output_tokens: int = 50,
) -> CallRecord:
    start = BASE + timedelta(milliseconds=start_ms)
    return CallRecord(
        provider=provider,
        model=model,
        start=start,
        first_token=start + timedelta(milliseconds=ttft_ms),
        end=start + timedelta(milliseconds=total_ms),
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )


def _report(*records: CallRecord) -> Report:
    return summarize(records)


def _anthropic_report(text: str) -> Report:
    return summarize(parse_log(text, LogFormat.ANTHROPIC))


def test_nearest_rank_matches_hand_calculated_ranks() -> None:
    assert nearest_rank([100, 200, 300, 400], 50) == 200
    assert nearest_rank([100, 200, 300, 400], 95) == 400
    assert nearest_rank([100, 200, 300, 400], 99) == 400
    assert nearest_rank(list(range(1, 21)), 95) == 19
    assert nearest_rank(list(range(1, 101)), 50) == 50
    assert nearest_rank(list(range(1, 101)), 95) == 95
    assert nearest_rank(list(range(1, 101)), 99) == 99
    assert nearest_rank([7], 1) == 7


@pytest.mark.parametrize("percent", [0, 101, True])
def test_nearest_rank_rejects_invalid_percent(percent: int) -> None:
    with pytest.raises(ConfigError):
        nearest_rank([1], percent)


def test_nearest_rank_rejects_empty_and_unsorted_values() -> None:
    with pytest.raises(InsufficientDataError):
        nearest_rank([], 50)
    with pytest.raises(ConfigError):
        nearest_rank([2, 1], 50)


def test_hand_calculated_fixture_matches_percentiles_exactly() -> None:
    report = _anthropic_report(anthropic_log())
    assert report.calls == 4
    (group,) = report.groups
    assert (group.provider, group.model) == ("anthropic", "claude-synthetic-1")
    assert group.ttft_ms == Percentiles(p50=200.0, p95=400.0, p99=400.0)
    assert group.total_latency_ms == Percentiles(p50=1500.0, p95=2500.0, p99=2500.0)
    assert group.tokens_per_second == pytest.approx(290 / 6)
    assert group.input_tokens == 400
    assert group.output_tokens == 290


def test_groups_are_sorted_by_provider_and_model() -> None:
    report = _report(
        make_record(provider="openai", model="b"),
        make_record(provider="anthropic", model="z"),
        make_record(provider="anthropic", model="a"),
    )
    assert [(g.provider, g.model) for g in report.groups] == [
        ("anthropic", "a"),
        ("anthropic", "z"),
        ("openai", "b"),
    ]
    assert _report().groups == ()


def test_tokens_per_second_uses_only_calls_with_generation_time() -> None:
    report = _report(
        make_record(ttft_ms=1000, total_ms=1000, output_tokens=5),
        make_record(start_ms=5000, ttft_ms=0, total_ms=1000, output_tokens=100),
    )
    assert report.groups[0].tokens_per_second == 100.0
    only_instant = _report(make_record(ttft_ms=500, total_ms=500))
    assert only_instant.groups[0].tokens_per_second is None


def test_identical_reports_have_no_regression() -> None:
    report = _anthropic_report(anthropic_log())
    assert compare_reports(report, report) == ()


def test_slower_first_token_p95_is_an_alert_with_exact_change() -> None:
    baseline = _anthropic_report(anthropic_log())
    current = _anthropic_report(anthropic_log(SLOWER_FIRST_TOKEN_TIMINGS))
    (alert,) = compare_reports(current, baseline)
    assert alert == Alert(
        provider="anthropic",
        model="claude-synthetic-1",
        metric=METRIC_TTFT_P95,
        baseline=400.0,
        current=600.0,
        change=0.5,
    )


def test_change_equal_to_tolerance_is_not_a_regression() -> None:
    baseline = _anthropic_report(anthropic_log())
    current = _anthropic_report(anthropic_log(SLOWER_FIRST_TOKEN_TIMINGS))
    assert compare_reports(current, baseline, tolerance=0.5) == ()
    assert len(compare_reports(current, baseline, tolerance=0.49)) == 1


def test_throughput_drop_and_total_latency_rise_are_alerts() -> None:
    baseline = _report(
        make_record(ttft_ms=100, total_ms=1100, output_tokens=100),
        make_record(start_ms=2000, ttft_ms=100, total_ms=1100, output_tokens=100),
    )
    current = _report(
        make_record(ttft_ms=100, total_ms=2100, output_tokens=100),
        make_record(start_ms=3000, ttft_ms=100, total_ms=2100, output_tokens=100),
    )
    alerts = compare_reports(current, baseline)
    assert {alert.metric for alert in alerts} == {
        METRIC_TOTAL_LATENCY_P95,
        METRIC_TOKENS_PER_SECOND,
    }
    throughput = next(alert for alert in alerts if alert.metric == METRIC_TOKENS_PER_SECOND)
    assert throughput.baseline == 100.0
    assert throughput.current == 50.0
    assert throughput.change == -0.5


def test_groups_absent_from_baseline_and_zero_baselines_are_not_compared() -> None:
    baseline = _report(make_record(model="a", ttft_ms=0, total_ms=1000))
    current = _report(
        make_record(model="a", ttft_ms=500, total_ms=1000),
        make_record(model="new", ttft_ms=9000, total_ms=9000),
    )
    assert compare_reports(current, baseline) == ()


@pytest.mark.parametrize("tolerance", [-0.1, math.nan, math.inf, 10.5])
def test_invalid_tolerance_is_rejected(tolerance: float) -> None:
    report = _report(make_record())
    with pytest.raises(ConfigError) as info:
        compare_reports(report, report, tolerance=tolerance)
    assert info.value.code == "invalid_config"


def test_zero_and_maximum_tolerance_are_accepted() -> None:
    report = _report(make_record())
    assert compare_reports(report, report, tolerance=0.0) == ()
    assert compare_reports(report, report, tolerance=MAX_TOLERANCE) == ()


def test_markdown_lists_percentiles_and_omits_regressions_without_baseline() -> None:
    text = render_markdown(_anthropic_report(anthropic_log()))
    assert "| Provider | Model | Calls | TTFT p50 (ms) | TTFT p95 (ms) | TTFT p99 (ms) " in text
    assert (
        "| anthropic | claude-synthetic-1 | 4 | 200.000 | 400.000 | 400.000 | 1500.000 "
        "| 2500.000 | 2500.000 | 48.333 |"
    ) in text
    assert "Regressions" not in text


def test_markdown_reports_regressions_with_signed_change() -> None:
    baseline = _anthropic_report(anthropic_log())
    current = _anthropic_report(anthropic_log(SLOWER_FIRST_TOKEN_TIMINGS))
    text = render_markdown(current, compare_reports(current, baseline))
    assert "Regressions detected: 1" in text
    assert "| anthropic | claude-synthetic-1 | ttft_p95_ms | 400.000 | 600.000 | +50.0% |" in text


def test_markdown_states_when_no_regression_was_found() -> None:
    report = _anthropic_report(anthropic_log())
    assert "No regressions detected." in render_markdown(report, ())


def test_markdown_escapes_pipes_and_replaces_control_characters() -> None:
    text = render_markdown(_report(make_record(model="a|b\tc")))
    assert "a\\|b?c" in text


def test_json_output_round_trips_and_marks_missing_throughput_as_null() -> None:
    report = _report(make_record(ttft_ms=500, total_ms=500))
    payload = json.loads(render_json(report))
    assert payload["calls"] == 1
    assert payload["groups"][0]["tokens_per_second"] is None
    assert payload["groups"][0]["ttft_ms"] == {"p50": 500.0, "p95": 500.0, "p99": 500.0}
    assert "regressions" not in payload
    assert json.loads(render_json(report, ()))["regressions"] == []


def test_json_output_lists_regressions_when_compared() -> None:
    baseline = _anthropic_report(anthropic_log())
    current = _anthropic_report(anthropic_log(SLOWER_FIRST_TOKEN_TIMINGS))
    payload = json.loads(render_json(current, compare_reports(current, baseline)))
    assert payload["regressions"][0]["metric"] == METRIC_TTFT_P95
    assert payload["regressions"][0]["change"] == 0.5
