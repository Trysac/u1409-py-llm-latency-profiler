# py-llm-latency-profiler

[![PyPI version](https://img.shields.io/pypi/v/trysac-py-llm-latency-profiler)](https://pypi.org/project/trysac-py-llm-latency-profiler/)
[![License: MIT](https://img.shields.io/pypi/l/trysac-py-llm-latency-profiler)](LICENSE)
[![CI](https://github.com/Trysac/u1409-py-llm-latency-profiler/actions/workflows/ci.yml/badge.svg)](https://github.com/Trysac/u1409-py-llm-latency-profiler/actions/workflows/ci.yml)

Analyzer of LLM call logs that measures TTFT, tokens per second and p95 per provider and model, with regression detection

## Problem

Describe in two or three sentences the concrete problem this utility solves, who hits it, and what
they do today without it. Replace this paragraph when the first real feature lands.

## Install

```sh
pip install trysac-py-llm-latency-profiler
# or
uv add trysac-py-llm-latency-profiler
```

Requires Python 3.10 or newer. No runtime dependencies.

## Usage

```python
import py_llm_latency_profiler

# normalize() trims surrounding whitespace and lower-cases the text.
print(py_llm_latency_profiler.normalize("  Hello World "))  # -> "hello world"

# Blank input is rejected explicitly instead of returning an empty string.
try:
    py_llm_latency_profiler.normalize("   ")
except ValueError as exc:
    print(f"rejected: {exc}")
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md) and [decisions](docs/decisions/)
- [Testing](docs/TESTING.md) and [security](docs/SECURITY.md)
- [Project record](docs/PROJECT.md) and [stack](docs/STACK.md)
- [Changelog](CHANGELOG.md) and [contributing guide](CONTRIBUTING.md)

## License

[MIT](LICENSE) (c) 2026 Miguel Gomez
