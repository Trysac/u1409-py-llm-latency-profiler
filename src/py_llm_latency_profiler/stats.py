"""Aggregation of call records into per-provider, per-model latency statistics."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from itertools import pairwise
from typing import Final

from .errors import ConfigError, InsufficientDataError
from .models import CallRecord, GroupStats, Percentiles, Report

__all__ = ["nearest_rank", "summarize"]

_PERCENTILE_TARGETS: Final = (50, 95, 99)
_US_PER_MS: Final = 1_000
_US_PER_SECOND: Final = 1_000_000


def nearest_rank(sorted_values: Sequence[int], percent: int) -> int:
    """Return the ``percent``-th percentile of ``sorted_values`` by the nearest-rank method.

    The 1-based rank is ``ceil(percent * n / 100)``, computed with integers so that no
    floating-point rounding can move it.

    Args:
        sorted_values: Values in ascending order.
        percent: An integer from 1 to 100.

    Raises:
        ConfigError: if ``percent`` is not an integer from 1 to 100, or the values are not sorted.
        InsufficientDataError: if there are no values.
    """
    if isinstance(percent, bool) or not 1 <= percent <= 100:
        raise ConfigError("percent must be an integer from 1 to 100")
    if not sorted_values:
        raise InsufficientDataError("cannot compute a percentile of no values")
    if any(earlier > later for earlier, later in pairwise(sorted_values)):
        raise ConfigError("values must be sorted in ascending order")
    rank = (percent * len(sorted_values) + 99) // 100
    return sorted_values[rank - 1]


def summarize(records: Iterable[CallRecord]) -> Report:
    """Group ``records`` by provider and model and compute their statistics.

    Returns:
        A report whose groups are sorted by ``(provider, model)``. An empty input gives an
        empty report.
    """
    items = list(records)
    grouped: dict[tuple[str, str], list[CallRecord]] = {}
    for record in items:
        grouped.setdefault((record.provider, record.model), []).append(record)
    groups = tuple(
        _group_stats(provider, model, grouped[(provider, model)])
        for provider, model in sorted(grouped)
    )
    return Report(calls=len(items), groups=groups)


def _group_stats(provider: str, model: str, records: list[CallRecord]) -> GroupStats:
    return GroupStats(
        provider=provider,
        model=model,
        calls=len(records),
        input_tokens=sum(record.input_tokens for record in records),
        output_tokens=sum(record.output_tokens for record in records),
        ttft_ms=_percentiles_ms([record.ttft_us for record in records]),
        total_latency_ms=_percentiles_ms([record.total_latency_us for record in records]),
        tokens_per_second=_tokens_per_second(records),
    )


def _percentiles_ms(values_us: list[int]) -> Percentiles:
    ordered = sorted(values_us)
    p50, p95, p99 = (nearest_rank(ordered, percent) / _US_PER_MS for percent in _PERCENTILE_TARGETS)
    return Percentiles(p50=p50, p95=p95, p99=p99)


def _tokens_per_second(records: list[CallRecord]) -> float | None:
    tokens = 0
    generation_us = 0
    for record in records:
        if record.generation_us > 0:
            tokens += record.output_tokens
            generation_us += record.generation_us
    if generation_us == 0:
        return None
    return tokens * _US_PER_SECOND / generation_us
