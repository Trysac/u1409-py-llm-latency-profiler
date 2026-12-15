"""Parsers for the three synthetic LLM call log formats.

Each format is JSON Lines: one JSON object per non-blank line. Timestamps are ISO 8601 strings with
a UTC offset; a trailing ``Z`` is accepted. See docs/METHODOLOGY.md for the field tables.

* ``anthropic``: ``model``, ``request_started_at``, ``first_token_at``, ``message_stopped_at`` and
  ``usage`` with ``input_tokens`` and ``output_tokens``.
* ``openai``: ``model``, ``timings`` with ``request``, ``first_chunk`` and ``done``, and ``usage``
  with ``prompt_tokens`` and ``completion_tokens``.
* ``generic``: ``provider``, ``model``, ``start``, ``first_token``, ``end``, ``input_tokens`` and
  ``output_tokens`` at the top level.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from datetime import datetime
from enum import Enum
from typing import Final

from .errors import ConfigError, LimitExceededError, LogParseError
from .limits import DEFAULT_LIMITS, Limits
from .models import CallRecord

__all__ = ["LogFormat", "parse_log"]

_JsonObject = Mapping[str, object]
_RecordParser = Callable[[_JsonObject, int, Limits], CallRecord]


class LogFormat(str, Enum):
    """The synthetic log formats understood by :func:`parse_log`."""

    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    GENERIC = "generic"


def parse_log(
    text: str,
    fmt: LogFormat | str,
    *,
    limits: Limits = DEFAULT_LIMITS,
) -> list[CallRecord]:
    """Parse a whole log text into normalized call records.

    Args:
        text: The log text, one JSON object per line. Blank lines are skipped.
        fmt: The log format, as :class:`LogFormat` or its string value.
        limits: Size, count and depth limits applied to the input.

    Returns:
        The records in input order.

    Raises:
        ConfigError: if ``fmt`` is not a known format.
        LimitExceededError: if the text, a line, the record count or a string exceeds ``limits``.
        LogParseError: if a line is not a JSON object or violates the format contract.
    """
    parser = _PARSERS[_coerce_format(fmt)]
    if _byte_length(text) > limits.max_input_bytes:
        raise LimitExceededError("log input exceeds max_input_bytes")
    records: list[CallRecord] = []
    for line_no, raw_line in enumerate(text.split("\n"), start=1):
        line = raw_line.strip()
        if not line:
            continue
        if _byte_length(line) > limits.max_line_bytes:
            raise LimitExceededError(f"line {line_no} exceeds max_line_bytes")
        if len(records) >= limits.max_records:
            raise LimitExceededError("log exceeds max_records")
        _check_depth(line, line_no, limits.max_json_depth)
        records.append(parser(_load_object(line, line_no), line_no, limits))
    return records


def _coerce_format(fmt: LogFormat | str) -> LogFormat:
    if isinstance(fmt, LogFormat):
        return fmt
    try:
        return LogFormat(fmt)
    except ValueError as exc:
        raise ConfigError("unknown log format") from exc


def _byte_length(value: str) -> int:
    return len(value.encode("utf-8", "surrogatepass"))


def _check_depth(line: str, line_no: int, max_depth: int) -> None:
    """Reject a line whose JSON nesting exceeds ``max_depth``; strings are ignored."""
    depth = 0
    in_string = False
    escaped = False
    for char in line:
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in "[{":
            depth += 1
            if depth > max_depth:
                raise LogParseError(f"line {line_no}: JSON nesting exceeds max_json_depth")
        elif char in "]}":
            depth -= 1


def _load_object(line: str, line_no: int) -> _JsonObject:
    try:
        value: object = json.loads(line, parse_constant=_reject_constant)
    except ValueError as exc:
        raise LogParseError(f"line {line_no}: not valid JSON") from exc
    if not isinstance(value, dict):
        raise LogParseError(f"line {line_no}: expected a JSON object")
    return value


def _reject_constant(_token: str) -> object:
    raise ValueError("non-finite numbers are not allowed")


def _field(obj: _JsonObject, key: str, line_no: int) -> object:
    if key not in obj:
        raise LogParseError(f"line {line_no}: missing field '{key}'")
    return obj[key]


def _text_field(obj: _JsonObject, key: str, line_no: int, limits: Limits) -> str:
    value = _field(obj, key, line_no)
    if not isinstance(value, str) or not value.strip():
        raise LogParseError(f"line {line_no}: field '{key}' must be a non-empty string")
    if len(value) > limits.max_string_length:
        raise LimitExceededError(f"line {line_no}: field '{key}' exceeds max_string_length")
    return value


def _token_field(obj: _JsonObject, key: str, line_no: int, limits: Limits) -> int:
    value = _field(obj, key, line_no)
    message = f"line {line_no}: field '{key}' must be an integer token count"
    if not isinstance(value, int) or isinstance(value, bool):
        raise LogParseError(message)
    if not 0 <= value <= limits.max_tokens:
        raise LogParseError(message)
    return value


def _timestamp_field(obj: _JsonObject, key: str, line_no: int, limits: Limits) -> datetime:
    text = _text_field(obj, key, line_no, limits)
    normalized = text[:-1] + "+00:00" if text[-1] in "Zz" else text
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        message = f"line {line_no}: field '{key}' is not an ISO 8601 timestamp"
        raise LogParseError(message) from exc
    if parsed.tzinfo is None:
        raise LogParseError(f"line {line_no}: field '{key}' needs a UTC offset")
    return parsed


def _object_field(obj: _JsonObject, key: str, line_no: int) -> _JsonObject:
    value = _field(obj, key, line_no)
    if not isinstance(value, dict):
        raise LogParseError(f"line {line_no}: field '{key}' must be a JSON object")
    return value


def _build_record(
    *,
    provider: str,
    model: str,
    start: datetime,
    first_token: datetime,
    end: datetime,
    input_tokens: int,
    output_tokens: int,
    line_no: int,
) -> CallRecord:
    if not start <= first_token <= end:
        raise LogParseError(f"line {line_no}: timestamps must satisfy start <= first token <= end")
    return CallRecord(
        provider=provider,
        model=model,
        start=start,
        first_token=first_token,
        end=end,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )


def _parse_anthropic(obj: _JsonObject, line_no: int, limits: Limits) -> CallRecord:
    usage = _object_field(obj, "usage", line_no)
    return _build_record(
        provider="anthropic",
        model=_text_field(obj, "model", line_no, limits),
        start=_timestamp_field(obj, "request_started_at", line_no, limits),
        first_token=_timestamp_field(obj, "first_token_at", line_no, limits),
        end=_timestamp_field(obj, "message_stopped_at", line_no, limits),
        input_tokens=_token_field(usage, "input_tokens", line_no, limits),
        output_tokens=_token_field(usage, "output_tokens", line_no, limits),
        line_no=line_no,
    )


def _parse_openai(obj: _JsonObject, line_no: int, limits: Limits) -> CallRecord:
    timings = _object_field(obj, "timings", line_no)
    usage = _object_field(obj, "usage", line_no)
    return _build_record(
        provider="openai",
        model=_text_field(obj, "model", line_no, limits),
        start=_timestamp_field(timings, "request", line_no, limits),
        first_token=_timestamp_field(timings, "first_chunk", line_no, limits),
        end=_timestamp_field(timings, "done", line_no, limits),
        input_tokens=_token_field(usage, "prompt_tokens", line_no, limits),
        output_tokens=_token_field(usage, "completion_tokens", line_no, limits),
        line_no=line_no,
    )


def _parse_generic(obj: _JsonObject, line_no: int, limits: Limits) -> CallRecord:
    return _build_record(
        provider=_text_field(obj, "provider", line_no, limits),
        model=_text_field(obj, "model", line_no, limits),
        start=_timestamp_field(obj, "start", line_no, limits),
        first_token=_timestamp_field(obj, "first_token", line_no, limits),
        end=_timestamp_field(obj, "end", line_no, limits),
        input_tokens=_token_field(obj, "input_tokens", line_no, limits),
        output_tokens=_token_field(obj, "output_tokens", line_no, limits),
        line_no=line_no,
    )


_PARSERS: Final[Mapping[LogFormat, _RecordParser]] = {
    LogFormat.ANTHROPIC: _parse_anthropic,
    LogFormat.OPENAI: _parse_openai,
    LogFormat.GENERIC: _parse_generic,
}
