"""Size and depth limits applied to untrusted input."""

from __future__ import annotations

from dataclasses import dataclass, fields
from typing import Final

from .errors import ConfigError

__all__ = ["DEFAULT_LIMITS", "Limits"]


@dataclass(frozen=True)
class Limits:
    """Upper bounds that protect parsing from oversized, deeply nested or unbounded input.

    Attributes:
        max_input_bytes: Largest accepted log text or log file, in UTF-8 bytes.
        max_line_bytes: Largest accepted single line, in UTF-8 bytes.
        max_records: Largest number of call records accepted from one log.
        max_string_length: Longest accepted string field, in characters.
        max_tokens: Largest accepted token count.
        max_json_depth: Deepest accepted nesting of JSON objects and arrays within one line.

    Raises:
        ConfigError: if any limit is not a positive integer.
    """

    max_input_bytes: int = 10 * 1024 * 1024
    max_line_bytes: int = 64 * 1024
    max_records: int = 100_000
    max_string_length: int = 256
    max_tokens: int = 10_000_000
    max_json_depth: int = 16

    def __post_init__(self) -> None:
        for field in fields(self):
            value = getattr(self, field.name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ConfigError(f"{field.name} must be a positive integer")


DEFAULT_LIMITS: Final[Limits] = Limits()
