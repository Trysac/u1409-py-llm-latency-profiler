"""Tests for reading call log files with size limits."""

from __future__ import annotations

from pathlib import Path

import pytest
from _fixtures import anthropic_log

from py_llm_latency_profiler import LimitExceededError, Limits, LogFormat, LogReadError, load_log


def test_reads_a_utf8_file_by_path_and_by_string(tmp_path: Path) -> None:
    path = tmp_path / "current.log"
    path.write_text(anthropic_log(), encoding="utf-8")
    assert len(load_log(path, LogFormat.ANTHROPIC)) == 4
    assert len(load_log(str(path), "anthropic")) == 4


def test_missing_file_is_a_read_error(tmp_path: Path) -> None:
    with pytest.raises(LogReadError) as info:
        load_log(tmp_path / "missing.log", "generic")
    assert info.value.code == "log_read_error"


def test_directory_is_a_read_error(tmp_path: Path) -> None:
    with pytest.raises(LogReadError):
        load_log(tmp_path, "generic")


def test_non_utf8_file_is_a_read_error(tmp_path: Path) -> None:
    path = tmp_path / "binary.log"
    path.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(LogReadError, match="UTF-8"):
        load_log(path, "generic")


def test_file_larger_than_the_limit_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "current.log"
    text = anthropic_log()
    path.write_text(text, encoding="utf-8")
    size = len(text.encode("utf-8"))
    with pytest.raises(LimitExceededError):
        load_log(path, "anthropic", limits=Limits(max_input_bytes=size - 1))
    assert len(load_log(path, "anthropic", limits=Limits(max_input_bytes=size))) == 4
