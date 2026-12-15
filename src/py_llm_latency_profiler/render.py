"""Markdown and JSON rendering of reports and regression alerts."""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Sequence

from .models import Alert, GroupStats, Report

__all__ = ["render_json", "render_markdown"]

_GROUP_HEADER = (
    "| Provider | Model | Calls | TTFT p50 (ms) | TTFT p95 (ms) | TTFT p99 (ms) "
    "| Latency p50 (ms) | Latency p95 (ms) | Latency p99 (ms) | Tokens/s |"
)
_GROUP_SEPARATOR = "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"
_ALERT_HEADER = "| Provider | Model | Metric | Baseline | Current | Change |"
_ALERT_SEPARATOR = "|---|---|---|---:|---:|---:|"


def render_markdown(report: Report, alerts: Sequence[Alert] | None = None) -> str:
    """Render ``report`` as a Markdown document.

    Args:
        report: The statistics to render.
        alerts: ``None`` when no baseline was compared, an empty sequence when the comparison
            found no regression, or the regressions found.
    """
    lines = [
        "# LLM latency report",
        "",
        f"Calls analysed: {report.calls}",
        "",
        _GROUP_HEADER,
        _GROUP_SEPARATOR,
    ]
    lines.extend(_group_row(group) for group in report.groups)
    lines.append("")
    if alerts is not None:
        lines.extend(_alert_section(alerts))
    return "\n".join(lines) + "\n"


def render_json(report: Report, alerts: Sequence[Alert] | None = None) -> str:
    """Render ``report`` as an indented JSON document with sorted keys.

    The ``regressions`` key is present only when ``alerts`` is not ``None``.
    """
    payload: dict[str, object] = {
        "calls": report.calls,
        "groups": [dataclasses.asdict(group) for group in report.groups],
    }
    if alerts is not None:
        payload["regressions"] = [dataclasses.asdict(alert) for alert in alerts]
    return json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n"


def _group_row(group: GroupStats) -> str:
    ttft = group.ttft_ms
    latency = group.total_latency_ms
    throughput = "n/a" if group.tokens_per_second is None else f"{group.tokens_per_second:.3f}"
    cells = [
        _cell(group.provider),
        _cell(group.model),
        str(group.calls),
        f"{ttft.p50:.3f}",
        f"{ttft.p95:.3f}",
        f"{ttft.p99:.3f}",
        f"{latency.p50:.3f}",
        f"{latency.p95:.3f}",
        f"{latency.p99:.3f}",
        throughput,
    ]
    return "| " + " | ".join(cells) + " |"


def _alert_section(alerts: Sequence[Alert]) -> list[str]:
    if not alerts:
        return ["No regressions detected.", ""]
    lines = [
        f"Regressions detected: {len(alerts)}",
        "",
        _ALERT_HEADER,
        _ALERT_SEPARATOR,
    ]
    for alert in alerts:
        lines.append(
            f"| {_cell(alert.provider)} | {_cell(alert.model)} | {_cell(alert.metric)} "
            f"| {alert.baseline:.3f} | {alert.current:.3f} | {alert.change * 100:+.1f}% |"
        )
    lines.append("")
    return lines


def _cell(text: str) -> str:
    printable = "".join(char if char.isprintable() else "?" for char in text)
    return printable.replace("\\", "\\\\").replace("|", "\\|")
