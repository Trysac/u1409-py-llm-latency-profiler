# Methodology

This document states how py_llm_latency_profiler computes its numbers. Every rule below is
implemented in the package and covered by the tests.

## Input formats

Each format is JSON Lines: one JSON object per non-blank line. Timestamps are ISO 8601 strings
with a UTC offset; a trailing `Z` is accepted, and a timestamp without an offset is rejected.

| Format | Fields |
|---|---|
| `anthropic` | `model`, `request_started_at`, `first_token_at`, `message_stopped_at`, `usage.input_tokens`, `usage.output_tokens` |
| `openai` | `model`, `timings.request`, `timings.first_chunk`, `timings.done`, `usage.prompt_tokens`, `usage.completion_tokens` |
| `generic` | `provider`, `model`, `start`, `first_token`, `end`, `input_tokens`, `output_tokens` |

The three formats are synthetic and defined by this project; they are not vendor log exports.

## Normalization

Every call must satisfy `start <= first_token <= end`. From these timestamps the profiler derives:

- time to first token (TTFT) = `first_token - start`;
- total latency = `end - start`;
- generation time = `end - first_token`.

Durations are kept as whole microseconds and reported in milliseconds.

## Percentiles

Calls are grouped by `(provider, model)`. Percentiles use the nearest-rank method: for `n` values
sorted ascending, the `p`-th percentile is the value at 1-based rank `ceil(p * n / 100)`. The rank
is computed with integers.

Hand-calculated example: four calls with TTFT 100, 200, 300 and 400 ms give p50 = 200 ms (rank 2),
p95 = 400 ms (rank 4) and p99 = 400 ms (rank 4). Total latencies of 1000, 1500, 2000 and 2500 ms
give p50 = 1500 ms, p95 = 2500 ms and p99 = 2500 ms.

## Tokens per second

Tokens per second of a group is the sum of output tokens divided by the sum of generation time,
over the calls whose generation time is positive. It is reported as `null` (or `n/a`) when no call
in the group has a positive generation time.

## Regression detection

The current report is compared with a baseline report, group by group, using groups present in
both. The relative change is `(current - baseline) / baseline`. A metric regresses when:

- `ttft_p95_ms` or `total_latency_p95_ms` rises by more than the tolerance;
- `tokens_per_second` falls by more than the tolerance.

A change exactly equal to the tolerance is not a regression. The default tolerance is 0.10. A
baseline value that is not positive cannot express a relative change and is not compared.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Success, no regression (or no baseline given) |
| 1 | A regression was detected against the baseline |
| 2 | Usage error, unreadable or invalid input, or no call records |

## Input limits

| Limit | Default |
|---|---|
| `max_input_bytes` | 10 MiB per log |
| `max_line_bytes` | 64 KiB per line |
| `max_records` | 100000 calls per log |
| `max_string_length` | 256 characters per string field |
| `max_tokens` | 10000000 per token count |
| `max_json_depth` | 16 nested objects or arrays per line |

Limits are configurable through the `Limits` dataclass. Error messages name fields and line
numbers and never echo raw input.
