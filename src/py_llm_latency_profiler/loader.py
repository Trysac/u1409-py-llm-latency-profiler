"""Reading call log files from disk, with the size limit enforced before parsing."""

from __future__ import annotations

import os
from pathlib import Path

from .errors import LimitExceededError, LogReadError
from .limits import DEFAULT_LIMITS, Limits
from .models import CallRecord
from .parsers import LogFormat, parse_log

__all__ = ["load_log"]


def load_log(
    path: str | os.PathLike[str],
    fmt: LogFormat | str,
    *,
    limits: Limits = DEFAULT_LIMITS,
) -> list[CallRecord]:
    """Read a UTF-8 log file and parse it with :func:`parse_log`.

    At most ``limits.max_input_bytes + 1`` bytes are read, so an oversized file is rejected
    without being loaded in full.

    Raises:
        LogReadError: if the file cannot be opened or read, or is not valid UTF-8.
        LimitExceededError: if the file is larger than ``limits.max_input_bytes``.
        ConfigError: if ``fmt`` is unknown.
        LogParseError: if a line violates the format contract.
    """
    try:
        with Path(path).open("rb") as handle:
            raw = handle.read(limits.max_input_bytes + 1)
    except OSError as exc:
        raise LogReadError(f"cannot read log file: {exc.strerror or 'unknown error'}") from exc
    if len(raw) > limits.max_input_bytes:
        raise LimitExceededError("log file exceeds max_input_bytes")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise LogReadError("log file is not valid UTF-8") from exc
    return parse_log(text, fmt, limits=limits)
