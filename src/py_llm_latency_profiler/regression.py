"""Regression detection: compare a current report against a baseline report."""

from __future__ import annotations

import math
from typing import Final

from .errors import ConfigError
from .models import Alert, GroupStats, Report

__all__ = [
    "DEFAULT_TOLERANCE",
    "MAX_TOLERANCE",
    "METRIC_TOKENS_PER_SECOND",
    "METRIC_TOTAL_LATENCY_P95",
    "METRIC_TTFT_P95",
    "compare_reports",
]

DEFAULT_TOLERANCE: Final[float] = 0.10
MAX_TOLERANCE: Final[float] = 10.0
METRIC_TTFT_P95: Final = "ttft_p95_ms"
METRIC_TOTAL_LATENCY_P95: Final = "total_latency_p95_ms"
METRIC_TOKENS_PER_SECOND: Final = "tokens_per_second"


def compare_reports(
    current: Report,
    baseline: Report,
    *,
    tolerance: float = DEFAULT_TOLERANCE,
) -> tuple[Alert, ...]:
    """Return the regressions of ``current`` relative to ``baseline``.

    Groups are matched by ``(provider, model)``; a group without a baseline counterpart is not
    compared. Per group, the p95 TTFT and the p95 total latency regress when they rise by more
    than ``tolerance``, and tokens per second regresses when it falls by more than ``tolerance``.
    The relative change is ``(current - baseline) / baseline``, so a change exactly equal to
    ``tolerance`` is not a regression. A baseline value that is not positive cannot express a
    relative change and is not compared.

    Raises:
        ConfigError: if ``tolerance`` is not a finite number from 0 to ``MAX_TOLERANCE``.
    """
    _check_tolerance(tolerance)
    baseline_groups = {(group.provider, group.model): group for group in baseline.groups}
    alerts: list[Alert] = []
    for group in current.groups:
        reference = baseline_groups.get((group.provider, group.model))
        if reference is not None:
            alerts.extend(_group_alerts(group, reference, tolerance))
    return tuple(alerts)


def _group_alerts(current: GroupStats, baseline: GroupStats, tolerance: float) -> list[Alert]:
    candidates = (
        _check(
            current,
            METRIC_TTFT_P95,
            baseline.ttft_ms.p95,
            current.ttft_ms.p95,
            tolerance,
            higher_is_worse=True,
        ),
        _check(
            current,
            METRIC_TOTAL_LATENCY_P95,
            baseline.total_latency_ms.p95,
            current.total_latency_ms.p95,
            tolerance,
            higher_is_worse=True,
        ),
        _check(
            current,
            METRIC_TOKENS_PER_SECOND,
            baseline.tokens_per_second,
            current.tokens_per_second,
            tolerance,
            higher_is_worse=False,
        ),
    )
    return [alert for alert in candidates if alert is not None]


def _check(
    group: GroupStats,
    metric: str,
    baseline_value: float | None,
    current_value: float | None,
    tolerance: float,
    *,
    higher_is_worse: bool,
) -> Alert | None:
    if baseline_value is None or current_value is None or baseline_value <= 0:
        return None
    change = (current_value - baseline_value) / baseline_value
    worsened = change > tolerance if higher_is_worse else change < -tolerance
    if not worsened:
        return None
    return Alert(
        provider=group.provider,
        model=group.model,
        metric=metric,
        baseline=baseline_value,
        current=current_value,
        change=change,
    )


def _check_tolerance(tolerance: float) -> None:
    if not math.isfinite(tolerance) or not 0 <= tolerance <= MAX_TOLERANCE:
        raise ConfigError(f"tolerance must be a finite number from 0 to {MAX_TOLERANCE:g}")
