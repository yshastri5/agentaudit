# Changelog

All notable changes to this project are documented here.
This project follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Core harness runner with step-by-step trace capture
- Fault injection module (truncation, malformed JSON, wrong type, empty
  result, silent error, stale data)
- Rule-based scorer (retry loops, scope violations, silent-failure
  acknowledgment, malformed calls)
- LLM-as-judge scorer with structured JSON verdicts
- Ollama adapter and OpenAI-compatible adapter (works with any hosted
  provider exposing the standard chat-completions tool schema)
- Four starter scenarios covering silent failure, scope violation,
  truncated output recovery, and retry loops
- HTML comparison report generator
- CLI (`agentaudit run`) via Typer
- CI workflow (lint, type-check, test) on Python 3.10/3.11

## [0.1.0] - 2026-08-20
- Initial project scaffold.
