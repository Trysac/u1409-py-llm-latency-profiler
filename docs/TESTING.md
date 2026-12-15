# Testing

## Running

```sh
uv run pytest --cov=py_llm_latency_profiler   # tests with coverage report
uv run ruff check .                            # lint
```

## Policy

- Tests exercise the public API and assert return values, raised exceptions and their codes and messages.
- Hand-calculated fixtures check percentiles exactly: TTFT 100, 200, 300, 400 ms give p50 200, p95 400, p99 400; total latency 1000, 1500, 2000, 2500 ms give p50 1500 and p95 2500.
- Tests are deterministic: no network, no live model, no wall clock.

## Layout

`tests/test_<module>.py` mirrors each public module, covering the parsers, limits, loader, statistics, regression, rendering, CLI and the module entry point (`__main__`). Shared fixtures go in `tests/conftest.py`.
