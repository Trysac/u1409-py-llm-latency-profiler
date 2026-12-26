"""Immutable data types produced and consumed by the profiler."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

__all__ = ["Alert", "CallRecord", "GroupStats", "Percentiles", "Report"]

_ONE_MICROSECOND = timedelta(microseconds=1)


@dataclass(frozen=True)
class CallRecord:
    """One normalized LLM call with timezone-aware timestamps.

    Invariant: ``start <= first_token <= end``. The parsers enforce it.
    """

    provider: str
    model: str
    start: datetime
    first_token: datetime
    end: datetime
    input_tokens: int
    output_tokens: int

    @property
    def ttft_us(self) -> int:
        """Time to first token in whole microseconds."""
        return (self.first_token - self.start) // _ONE_MICROSECOND

    @property
    def total_latency_us(self) -> int:
        """Total call latency in whole microseconds."""
        return (self.end - self.start) // _ONE_MICROSECOND

    @property
    def generation_us(self) -> int:
        """Time from the first token to the end of the call, in whole microseconds."""
        return (self.end - self.first_token) // _ONE_MICROSECOND


@dataclass(frozen=True)
class Percentiles:
    """Nearest-rank percentiles of a duration, in milliseconds."""

    p50: float
    p95: float
    p99: float


@dataclass(frozen=True)
class GroupStats:
    """Statistics of all calls of one provider and model.

    ``tokens_per_second`` is ``None`` when no call has a positive generation time.
    """

    provider: str
    model: str
    calls: int
    input_tokens: int
    output_tokens: int
    ttft_ms: Percentiles
    total_latency_ms: Percentiles
    tokens_per_second: float | None


@dataclass(frozen=True)
class Report:
    """Statistics of a whole log, one group per provider and model, sorted by name."""

    calls: int
    groups: tuple[GroupStats, ...]


@dataclass(frozen=True)
class Alert:
    """A regression of one metric of one provider and model against the baseline.

    ``change`` is the relative change ``(current - baseline) / baseline``.
    """

    provider: str
    model: str
    metric: str
    baseline: float
    current: float
    change: float
