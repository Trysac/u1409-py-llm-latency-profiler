# py-llm-latency-profiler

[![PyPI version](https://img.shields.io/pypi/v/trysac-py-llm-latency-profiler)](https://pypi.org/project/trysac-py-llm-latency-profiler/)
[![License: MIT](https://img.shields.io/pypi/l/trysac-py-llm-latency-profiler)](LICENSE)
[![CI](https://github.com/Trysac/u1409-py-llm-latency-profiler/actions/workflows/ci.yml/badge.svg)](https://github.com/Trysac/u1409-py-llm-latency-profiler/actions/workflows/ci.yml)

Analyzes LLM call logs and reports time to first token (TTFT), total latency and tokens per second with p50, p95 and p99 percentiles per provider and model, and flags regressions against a baseline log.

## Problem

LLM latency drifts without anyone noticing, and averages hide the slow tail. This library reads call logs in three synthetic JSON Lines formats, normalizes the timings, and reports nearest-rank percentiles and tokens per second per provider and model. It also compares a current log with a baseline and reports regressions beyond a relative tolerance.

## Install

```sh
pip install trysac-py-llm-latency-profiler
# or
uv add trysac-py-llm-latency-profiler
```

Requires Python 3.10 or newer. No runtime dependencies.

## Usage

```python
from py_llm_latency_profiler import compare_reports, load_log, render_markdown, summarize

current = summarize(load_log("current.log", "anthropic"))
baseline = summarize(load_log("baseline.log", "anthropic"))
alerts = compare_reports(current, baseline, tolerance=0.10)
print(render_markdown(current, alerts))
raise SystemExit(1 if alerts else 0)
```

CLI (exit code 0 on success, 1 on regression, 2 on usage or input error):

```sh
python -m py_llm_latency_profiler analyze current.log --format anthropic \
  --baseline baseline.log --tolerance 0.1 --output markdown
```

## Public API

- `load_log(path, fmt, *, limits=DEFAULT_LIMITS)` reads a UTF-8 file and returns `list[CallRecord]`.
- `parse_log(text, fmt, *, limits=DEFAULT_LIMITS)` parses text. `fmt` is `LogFormat` or one of `"anthropic"`, `"openai"`, `"generic"`.
- `summarize(records)` returns a `Report` with one `GroupStats` per `(provider, model)`, sorted by name.
- `compare_reports(current, baseline, tolerance=DEFAULT_TOLERANCE)` returns a tuple of `Alert`. `DEFAULT_TOLERANCE` is 0.10.
- `render_markdown(report, alerts=None)` and `render_json(report, alerts=None)` produce text output. The JSON `regressions` key is present only when alerts are given.
- `nearest_rank(sorted_values, percent)` computes one nearest-rank percentile.
- Errors derive from `ProfilerError` and carry a `code`: `ConfigError` (`invalid_config`), `InsufficientDataError` (`insufficient_data`), `LimitExceededError` (`limit_exceeded`), `LogParseError` (`log_parse_error`), `LogReadError` (`log_read_error`).
- `Limits` fields: `max_input_bytes` (10 MiB), `max_line_bytes` (64 KiB), `max_records` (100,000), `max_string_length` (256), `max_tokens` (10,000,000), `max_json_depth` (16). Values must be positive integers.

Limits: tokens per second is `None` when no call has a positive generation time. Regression checks compare only p95 TTFT, p95 total latency and tokens per second. A baseline value that is not positive is not compared. Tolerance must be a finite number from 0 to the library maximum; a change exactly equal to the tolerance is not a regression.

## How to verify

```sh
make ci
# or individually
uv run ruff check .
uv run pytest
```

## Security

See [docs/SECURITY.md](docs/SECURITY.md) for the threat model and input limits.

## Documentation

- [Architecture](docs/ARCHITECTURE.md) and [decisions](docs/decisions/)
- [Testing](docs/TESTING.md) and [security](docs/SECURITY.md)
- [Project record](docs/PROJECT.md) and [stack](docs/STACK.md)
- [Changelog](CHANGELOG.md) and [contributing guide](CONTRIBUTING.md)

## License

[MIT](LICENSE) (c) 2026 Miguel Gomez
