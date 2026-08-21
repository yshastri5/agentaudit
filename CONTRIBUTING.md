# Contributing to agentaudit

Thanks for considering a contribution. This project is young and the easiest
ways to help right now are:

- **New scenarios** — add a YAML file to `scenarios/` targeting a failure mode
  not yet covered (see `src/agentaudit/models.py::FailureMode` for the taxonomy).
- **New adapters** — implement `ModelAdapter` in `src/agentaudit/adapters/` for
  a provider not yet supported.
- **Better rule-based checks** — deterministic checks in
  `src/agentaudit/scoring/rule_based.py` are cheap and reliable; more of them
  reduces reliance on the LLM judge.

## Development setup

```bash
git clone https://github.com/yshastri5/agentaudit.git
cd agentaudit
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## Running tests

```bash
pytest
ruff check src tests
mypy src
```

## Adding a scenario

Create a new YAML file in `scenarios/` following the shape of the existing
examples. Every scenario needs:

- `id` — unique, snake_case
- `target_failure_mode` — one of the `FailureMode` enum values
- `prompt` — the task given to the agent under test
- `available_tools` — which mock tools the agent can call
- optionally `fault_injection` — `{tool, kind}` to corrupt that tool's output

Run it directly against a model to sanity-check before opening a PR:

```bash
agentaudit run --model llama3.1:8b --scenarios-dir scenarios
```

## Pull requests

- Keep PRs focused on one change.
- Add or update tests for anything in `src/agentaudit/`.
- Run `ruff check` and `pytest` locally before pushing — CI will run both.
