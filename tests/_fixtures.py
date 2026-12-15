"""Synthetic call logs shared by the tests.

Every value is hand-calculated from ``BASE_TIMINGS`` (all times on 2024-05-01, UTC):

* time to first token in ms: 100, 200, 300, 400
* total latency in ms: 1000, 1500, 2000, 2500
* generation time (end minus first token) in ms: 900, 1300, 1700, 2100
* output tokens: 50, 60, 80, 100
"""

from __future__ import annotations

import json
from typing import Final

Timing = tuple[str, str, str, int, int]

BASE_TIMINGS: Final[tuple[Timing, ...]] = (
    ("10:00:00.000", "10:00:00.100", "10:00:01.000", 120, 50),
    ("10:00:02.000", "10:00:02.200", "10:00:03.500", 80, 60),
    ("10:00:05.000", "10:00:05.300", "10:00:07.000", 90, 80),
    ("10:00:10.000", "10:00:10.400", "10:00:12.500", 110, 100),
)

# The same calls, except that the fourth first token arrives 200 ms later.
SLOWER_FIRST_TOKEN_TIMINGS: Final[tuple[Timing, ...]] = (
    *BASE_TIMINGS[:3],
    ("10:00:10.000", "10:00:10.600", "10:00:12.500", 110, 100),
)


def _ts(clock: str) -> str:
    return f"2024-05-01T{clock}Z"


def _lines(rows: list[dict[str, object]]) -> str:
    return "\n".join(json.dumps(row) for row in rows) + "\n"


def anthropic_log(timings: tuple[Timing, ...] = BASE_TIMINGS) -> str:
    """Return an Anthropic-style log with one line per timing row."""
    return _lines(
        [
            {
                "model": "claude-synthetic-1",
                "request_started_at": _ts(start),
                "first_token_at": _ts(first),
                "message_stopped_at": _ts(end),
                "usage": {"input_tokens": tin, "output_tokens": tout},
            }
            for start, first, end, tin, tout in timings
        ]
    )


def openai_log(timings: tuple[Timing, ...] = BASE_TIMINGS) -> str:
    """Return an OpenAI-style log with one line per timing row."""
    return _lines(
        [
            {
                "model": "gpt-synthetic-1",
                "timings": {
                    "request": _ts(start),
                    "first_chunk": _ts(first),
                    "done": _ts(end),
                },
                "usage": {"prompt_tokens": tin, "completion_tokens": tout},
            }
            for start, first, end, tin, tout in timings
        ]
    )


def generic_log(timings: tuple[Timing, ...] = BASE_TIMINGS) -> str:
    """Return a generic log with one line per timing row."""
    return _lines(
        [
            {
                "provider": "acme-cloud",
                "model": "acme-large",
                "start": _ts(start),
                "first_token": _ts(first),
                "end": _ts(end),
                "input_tokens": tin,
                "output_tokens": tout,
            }
            for start, first, end, tin, tout in timings
        ]
    )
