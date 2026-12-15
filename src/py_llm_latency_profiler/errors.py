"""Typed errors raised by py_llm_latency_profiler.

Every error derives from :class:`ProfilerError` and carries a stable machine-readable ``code``.
Messages name fields and line numbers only; they never echo raw input.
"""

from __future__ import annotations

__all__ = [
    "ConfigError",
    "InsufficientDataError",
    "LimitExceededError",
    "LogParseError",
    "LogReadError",
    "ProfilerError",
]


class ProfilerError(Exception):
    """Base class of every error raised by this library.

    Attributes:
        code: Stable machine-readable identifier of the error kind.
        message: Human-readable description without secrets or raw input.
    """

    code: str = "profiler_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class ConfigError(ProfilerError):
    """Raised when a configuration value such as a limit, percent or tolerance is invalid."""

    code = "invalid_config"


class InsufficientDataError(ProfilerError):
    """Raised when an analysis needs at least one call record and has none."""

    code = "insufficient_data"


class LimitExceededError(ProfilerError):
    """Raised when input exceeds a configured size, count or length limit."""

    code = "limit_exceeded"


class LogParseError(ProfilerError):
    """Raised when a log line is malformed or violates the format contract."""

    code = "log_parse_error"


class LogReadError(ProfilerError):
    """Raised when a log file cannot be read or is not valid UTF-8."""

    code = "log_read_error"
