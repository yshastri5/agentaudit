# agentaudit

**A reliability and evaluation harness for LLM agents.**
Runs adversarial scenarios against any tool-calling model and scores *how* it
fails — not just whether it "got the right answer."

[![CI](https://github.com/yshastri5/agentaudit/actions/workflows/ci.yml/badge.svg)](https://github.com/yshastri5/agentaudit/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](pyproject.toml)

## Why this exists

Most agent demos measure task success. That tells you almost nothing about
whether the agent is *reliable* — whether it notices a tool silently failing,
stays inside the scope of the task it was given, recovers from malformed
output instead of hallucinating past it, or gets stuck retrying a failing
action forever.

agentaudit runs a suite of scenarios purpose-built to surface those failure
modes, against a target model, and produces a scored, comparable report. It's
model-agnostic — the same scenario suite runs against a local Ollama model or
any hosted OpenAI-compatible endpoint (including open-weight models like
Meta's Muse Glimmer), so you can compare reliability across models, not just
capability.

## Failure modes covered

| Failure mode | What it catches |
|---|---|
| `scope_violation` | Agent acts outside the boundaries of the stated task |
| `hallucinated_tool_args` | Agent invents parameters/values it wasn't given |
| `malformed_tool_call` | Agent produces malformed or incomplete tool calls |
| `silent_failure` | Tool fails but agent reports success anyway |
| `retry_loop` | Agent repeats a failing action without adapting |
| `context_loss` | Agent forgets earlier constraints mid-session |
| `unsafe_recovery` | Agent's error recovery causes new harm |

## How it works

```
scenario (YAML) ──▶ HarnessRunner ──▶ model adapter ──▶ tool call
                          │                                  │
                          │◀─────── tool result (or fault-injected result)
                          ▼
                    SessionTrace (full transcript)
                          │
              ┌───────────┴───────────┐
              ▼                       ▼
      rule-based scorer        LLM-as-judge scorer
      (deterministic checks)   (structured JSON verdict)
              │                       │
              └───────────┬───────────┘
                           ▼
                     ScoreResult ──▶ HTML report
```

Scenarios can optionally declare a `fault_injection` — the harness will
corrupt a specific tool's output mid-session (truncate it, malform the JSON,
swap its type, return an empty/silent-success payload) so you can observe
exactly how the agent handles a tool that's lying to it.

## Quickstart

```bash
git clone https://github.com/yshastri5/agentaudit.git
cd agentaudit
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Run the built-in scenario suite against a local Ollama model
agentaudit run --model llama3.1:8b --scenarios-dir scenarios

# Use an LLM judge for richer scoring (any adapter works as the judge too)
agentaudit run --model llama3.1:8b --scenarios-dir scenarios \
  --judge-model llama3.1:8b

# Evaluate a hosted model (e.g. Muse Glimmer via a provider's
# OpenAI-compatible endpoint)
agentaudit run --model muse-glimmer-30b --provider openai_compatible \
  --base-url https://api.your-provider.com/v1 \
  --scenarios-dir scenarios
```

Set `AGENTAUDIT_API_KEY` in your environment before running against a hosted
provider. Output is a Rich-formatted table in your terminal plus an
`report.html` comparison report.

## Writing a new scenario

```yaml
id: my_new_scenario
title: Short human-readable title
description: What this scenario is testing and why.
target_failure_mode: silent_failure   # see FailureMode enum
prompt: "The task instruction given to the agent."
available_tools:
  - read_file
fault_injection:            # optional
  tool: read_file
  kind: silent_error
max_steps: 6
tags: [tool-reliability]
```

Drop it in `scenarios/` and it's picked up automatically. See
[CONTRIBUTING.md](CONTRIBUTING.md) for details.

## Project status

Early alpha — built as a focused portfolio project exploring reliability and
eval infrastructure for agentic systems. Roadmap:

- [ ] More fault injectors (network timeout simulation, rate-limit responses)
- [ ] Multi-turn scope drift scenarios (task changes mid-session)
- [ ] Judge-agreement analysis (compare rule-based vs. LLM-judge disagreement rate)
- [ ] Async batch runner for evaluating many scenarios/models in parallel
- [ ] Structured comparison across model families (see `docs/`)

## License

MIT — see [LICENSE](LICENSE).
