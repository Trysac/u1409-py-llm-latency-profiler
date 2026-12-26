# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Added py_llm_latency_profiler: parsers for three synthetic LLM call log formats, per-provider and per-model TTFT, total latency p50/p95/p99 and tokens per second, baseline regression detection with a tolerance, Markdown and JSON reports, and a CLI with exit codes 0, 1 and 2.
- Initial project structure from the factory utility template.
