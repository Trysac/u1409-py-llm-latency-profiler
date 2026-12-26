# Security notes

## Threat model

`trysac-py-llm-latency-profiler` has no runtime dependencies. Its only I/O is reading one log file in `load_log` and the CLI. Input is treated as untrusted.

Defended:

- **Oversized input**: `load_log` reads at most `max_input_bytes + 1` bytes; `parse_log` rejects text over `max_input_bytes`, lines over `max_line_bytes`, more than `max_records` records and string fields over `max_string_length` characters.
- **Deep nesting**: each line is checked for JSON nesting deeper than `max_json_depth` before parsing.
- **Non-finite numbers**: `NaN`, `Infinity` and `-Infinity` are rejected at JSON parse time.
- **Invalid encoding**: files that are not valid UTF-8 raise `LogReadError`.
- **Invalid tokens and timestamps**: token counts must be integers within `max_tokens` (booleans rejected); timestamps must be ISO 8601 with a UTC offset and must satisfy start <= first token <= end.
- **Information leakage in errors**: messages name fields and line numbers only and do not echo raw input.
- **Unsafe deserialization**: the library never uses `eval`, `exec` or pickle.

Not defended:

- Log content is not authenticated; a caller that supplies a forged log gets a forged report.
- The limits are caller-tunable through `Limits`; a caller that raises them accepts the larger memory use.
- The library does not sandbox the file path it is given; path selection is the caller's responsibility.
- Output is plain text or JSON; it is not escaped for HTML or shell contexts.

## Publishing

Releases are published to PyPI with trusted publishing (OIDC) when available, never with a long-lived token stored in the repository.

To report a vulnerability, see [SECURITY.md](../SECURITY.md).
