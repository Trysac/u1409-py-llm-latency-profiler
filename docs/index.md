# py-llm-latency-profiler

Analyzer of LLM call logs. It reads Anthropic-style, OpenAI-style and generic JSON Lines logs and
reports TTFT, total latency (p50, p95, p99) and tokens per second per provider and model. It can
compare a log to a baseline and flag regressions with a configurable tolerance.

```sh
python -m py_llm_latency_profiler analyze current.log --format anthropic --baseline base.log
```

Exit codes: 0 success, 1 regression found, 2 usage error. See [methodology](METHODOLOGY.md).
