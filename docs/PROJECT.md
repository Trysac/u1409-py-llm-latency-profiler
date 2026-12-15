# Project record

## Objective

Analyze LLM call logs and report time to first token, total latency and tokens per second with p50, p95 and p99 per provider and model, and flag regressions of a current log against a baseline.

## Scope

- In scope: parsing three synthetic JSON Lines log formats (anthropic, openai, generic) into normalized call records; nearest-rank percentiles and tokens per second per provider and model; baseline regression detection with a relative tolerance; Markdown and JSON output; a CLI with exit codes 0 (success), 1 (regression) and 2 (usage or input error).
- Out of scope: calling any live model or remote service; runtime dependencies; uploading to a package registry from this repository.

## Timeline

| Date | Event |
|---|---|
| 2026 | Repository created from the factory utility template. |

## Effort metrics

Measured values only; a value that has not been measured stays "pending measurement".

| Metric | Value |
|---|---|
| Tokens (input / output) | 384387 / 136979 |
| Hours (human) | pending measurement |
| Cost (USD) | 0.2783 |

## Factory run u1409 (measured from API usage)

| Date (UTC) | Phase | Model | Batch | Input | Output | Cache write | Cache read | Cost (USD) |
|---|---|---|---|---|---|---|---|---|
| 2026-12-15 | generation | claude-haiku-5-5 | yes | 887 | 128000 | 5231 | 0 | 0.0326 |
| 2026-12-15 | fix-1 | claude-sonnet-5-5 | yes | 14 | 1694 | 29623 | 122638 | 0.0739 |
| 2026-12-15 | audit | claude-sonnet-5-5 | yes | 6 | 1014 | 26826 | 27845 | 0.0601 |
| 2026-12-15 | fix-2 | claude-sonnet-5-5 | yes | 14 | 1814 | 30963 | 115393 | 0.0768 |
| 2026-12-15 | docs | claude-haiku-5-5 | yes | 117590 | 4457 | 0 | 0 | 0.0350 |

Total: $0.2783. Prices: Anthropic list prices. Providers serve the current version of each model id, so the date tells which version answered; versions, launch stages and price sources per line are in the factory's model register (docs/MODELS.md).

### Run summary

| Field | Value |
|---|---|
| Configuration | config-3 |
| Generation model | claude-haiku-5-5 |
| Generation effort | high |
| Fix rounds | 2 |
| Elapsed (queue to ready) | 246.2 min |

| Round | Gate results |
|---|---|
| 0 | lint failed |
| 1 | lint ok, format ok, types ok, security ok, semgrep ok, conformance ok, tests ok, docs ok, secrets ok, audit ok, osv ok |
| 2 | lint ok, format ok, types ok, security ok, semgrep ok, conformance ok, tests ok, docs ok, secrets ok, audit ok, osv ok |
