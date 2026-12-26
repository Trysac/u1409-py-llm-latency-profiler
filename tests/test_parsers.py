"""Tests for the synthetic log parsers and their input limits."""

from __future__ import annotations

import json
from dataclasses import fields
from datetime import datetime, timedelta, timezone

import pytest
from _fixtures import BASE_TIMINGS, anthropic_log, generic_log, openai_log

from py_llm_latency_profiler import (
    ConfigError,
    LimitExceededError,
    Limits,
    LogFormat,
    LogParseError,
    parse_log,
)

START = datetime(2024, 5, 1, 10, 0, 0, tzinfo=timezone.utc)

GENERIC_ROW: dict[str, object] = {
    "provider": "acme-cloud",
    "model": "acme-large",
    "start": "2024-05-01T10:00:00.000Z",
    "first_token": "2024-05-01T10:00:00.100Z",
    "end": "2024-05-01T10:00:01.000Z",
    "input_tokens": 10,
    "output_tokens": 20,
}


def _generic(**changes: object) -> str:
    return json.dumps({**GENERIC_ROW, **changes})


@pytest.mark.parametrize(
    ("fmt", "text", "provider", "model"),
    [
        (LogFormat.ANTHROPIC, anthropic_log(), "anthropic", "claude-synthetic-1"),
        (LogFormat.OPENAI, openai_log(), "openai", "gpt-synthetic-1"),
        (LogFormat.GENERIC, generic_log(), "acme-cloud", "acme-large"),
    ],
)
def test_each_format_normalizes_timestamps_and_tokens(
    fmt: LogFormat, text: str, provider: str, model: str
) -> None:
    records = parse_log(text, fmt)
    assert {(record.provider, record.model) for record in records} == {(provider, model)}
    assert [record.start for record in records] == [
        START + timedelta(seconds=offset) for offset in (0, 2, 5, 10)
    ]
    assert records[0].first_token == START + timedelta(milliseconds=100)
    assert records[0].end == START + timedelta(seconds=1)
    assert [record.ttft_us for record in records] == [100_000, 200_000, 300_000, 400_000]
    assert [record.total_latency_us for record in records] == [
        1_000_000,
        1_500_000,
        2_000_000,
        2_500_000,
    ]
    assert [record.input_tokens for record in records] == [120, 80, 90, 110]
    assert [record.output_tokens for record in records] == [50, 60, 80, 100]


def test_numeric_offsets_describe_the_same_instant() -> None:
    (record,) = parse_log(
        _generic(
            start="2024-05-01T12:00:00.000+02:00",
            first_token="2024-05-01T12:00:00.100+02:00",
            end="2024-05-01T12:00:01.000+02:00",
        ),
        LogFormat.GENERIC,
    )
    assert record.start == START
    assert record.ttft_us == 100_000
    assert record.total_latency_us == 1_000_000


def test_lowercase_z_suffix_is_accepted() -> None:
    (record,) = parse_log(
        _generic(
            start="2024-05-01T10:00:00.000z",
            first_token="2024-05-01T10:00:00.100z",
            end="2024-05-01T10:00:01.000z",
        ),
        "generic",
    )
    assert record.end == START + timedelta(seconds=1)


@pytest.mark.parametrize(
    "line",
    [
        _generic(start="2024-05-01T10:00:00.000"),
        _generic(start="not-a-time"),
        _generic(first_token="2024-05-01T09:59:59.000Z"),
        _generic(end="2024-05-01T10:00:00.050Z"),
        _generic(model=""),
        _generic(model="   "),
        _generic(model=42),
        _generic(input_tokens=-1),
        _generic(input_tokens=True),
        _generic(input_tokens=1.5),
        _generic(output_tokens="20"),
        _generic(output_tokens=10_000_001),
        "[1, 2]",
        "42",
        "{not json",
        '{"input_tokens": NaN}',
    ],
)
def test_malformed_generic_lines_raise_parse_error(line: str) -> None:
    with pytest.raises(LogParseError) as info:
        parse_log(line, LogFormat.GENERIC)
    assert info.value.code == "log_parse_error"


def test_missing_field_and_non_object_field_are_reported() -> None:
    row = {key: value for key, value in GENERIC_ROW.items() if key != "end"}
    with pytest.raises(LogParseError, match="missing field 'end'"):
        parse_log(json.dumps(row), LogFormat.GENERIC)
    with pytest.raises(LogParseError, match="must be a JSON object"):
        parse_log('{"model": "m", "usage": 5}', LogFormat.ANTHROPIC)


def test_unknown_format_is_a_config_error() -> None:
    with pytest.raises(ConfigError) as info:
        parse_log("", "xml")
    assert info.value.code == "invalid_config"


def test_blank_lines_and_crlf_endings_are_handled() -> None:
    assert parse_log("", "anthropic") == []
    assert parse_log("\n  \n", LogFormat.OPENAI) == []
    text = generic_log(BASE_TIMINGS[:1]).replace("\n", "\r\n")
    assert len(parse_log("\r\n" + text, "generic")) == 1


def test_input_size_limits_are_enforced() -> None:
    text = anthropic_log()
    size = len(text.encode("utf-8"))
    with pytest.raises(LimitExceededError, match="max_input_bytes"):
        parse_log(text, "anthropic", limits=Limits(max_input_bytes=size - 1))
    assert len(parse_log(text, "anthropic", limits=Limits(max_input_bytes=size))) == 4


def test_line_and_record_limits_are_enforced() -> None:
    text = generic_log()
    line_size = len(text.splitlines()[0].encode("utf-8"))
    with pytest.raises(LimitExceededError, match="max_line_bytes"):
        parse_log(text, "generic", limits=Limits(max_line_bytes=line_size - 1))
    with pytest.raises(LimitExceededError, match="max_records"):
        parse_log(text, "generic", limits=Limits(max_records=3))
    assert len(parse_log(text, "generic", limits=Limits(max_records=4))) == 4


def test_string_length_limit_and_short_error_messages() -> None:
    with pytest.raises(LimitExceededError) as info:
        parse_log(_generic(model="m" * 300), "generic")
    assert len(info.value.message) <= 200
    assert "mmmm" not in info.value.message
    with pytest.raises(LimitExceededError, match="max_string_length"):
        parse_log(_generic(), "generic", limits=Limits(max_string_length=5))


def test_nesting_beyond_max_json_depth_is_rejected() -> None:
    line = '{"a": ' + "[" * 3 + "]" * 3 + "}"
    with pytest.raises(LogParseError, match="max_json_depth"):
        parse_log(line, LogFormat.GENERIC, limits=Limits(max_json_depth=3))
    with pytest.raises(LogParseError, match="missing field 'provider'"):
        parse_log(line, LogFormat.GENERIC, limits=Limits(max_json_depth=4))


def test_brackets_and_escaped_quotes_inside_strings_do_not_count_toward_depth() -> None:
    model = 'q"' + "[" * 20
    (record,) = parse_log(_generic(model=model), LogFormat.GENERIC, limits=Limits(max_json_depth=1))
    assert record.model == model


@pytest.mark.parametrize("field", [item.name for item in fields(Limits)])
def test_limits_must_be_positive_integers(field: str) -> None:
    with pytest.raises(ConfigError):
        Limits(**{field: 0})
    with pytest.raises(ConfigError):
        Limits(**{field: True})
