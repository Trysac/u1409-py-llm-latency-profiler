# Use nearest-rank percentiles and a relative-tolerance baseline check, with no runtime dependencies

Status: accepted (generated, pending human review)

## Context

The tool must report p50, p95 and p99 of time to first token and total latency per provider and model, plus tokens per second, and flag regressions against a baseline. Averages hide the slow tail, so percentiles are required. Percentiles must be reproducible by hand for the acceptance fixture, and the library must run offline with no external services. Untrusted log files must be size-limited.

## Decision

Use the nearest-rank percentile method computed with integer arithmetic on whole microseconds. Compare a current report with a baseline by relative change per matched (provider, model) group, flagging p95 TTFT and p95 total latency rises and tokens-per-second falls beyond a configurable tolerance (default 0.10, boundary inclusive). Parse three synthetic JSON Lines formats with the standard library only. Enforce byte, line, record, string, token and nesting limits, and raise typed errors with stable codes.

## Consequences

Results are deterministic and hand-checkable, and the library has no runtime dependencies. Nearest-rank percentiles are coarser than interpolated ones for small samples, which the report does not hide because the call count is shown next to each group. Regressions are judged only on p95 metrics and throughput, so a regression that affects only p50 is not flagged. Groups that exist only in the baseline or only in the current log are not compared. Adding a new log format requires a new parser and a documentation update.
