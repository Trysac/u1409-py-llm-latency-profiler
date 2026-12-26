# Architecture

## Purpose

`trysac-py-llm-latency-profiler` (import name `py_llm_latency_profiler`) is a small, dependency-free Python library that analyzes LLM call logs: it measures TTFT, total latency and tokens per second with p50, p95 and p99 percentiles per provider and model, and detects regressions against a baseline.

## Shape

```text
caller code / CLI --> py_llm_latency_profiler (public API in __init__.py)
                          |
                          +-- loader.py   (file read, size check, UTF-8)
                          +-- parsers.py  (JSON Lines -> CallRecord, limits)
                          +-- stats.py    (summarize, nearest_rank)
                          +-- regression.py (compare_reports, tolerance)
                          +-- render.py   (Markdown and JSON output)
                          +-- cli.py      (argparse, exit codes)
```

- **Public API**: the names listed in `__all__` of `src/py_llm_latency_profiler/__init__.py`.
- **Errors**: invalid input raises typed subclasses of `ProfilerError`, each with a stable `code`. Messages name fields and line numbers and never echo raw input.
- **Side effects**: the only I/O is `load_log` (reading a file) and the CLI (reading files, writing stdout and stderr).

## Quality contract

The gates are run by `uv run pytest` and `uv run ruff check .`. See [TESTING.md](TESTING.md).

## Decisions

Architecture decisions are recorded in [decisions/](decisions/) as numbered ADRs.
