"""Loads scenario definitions from YAML files into Scenario objects."""

from __future__ import annotations

from pathlib import Path

import yaml

from agentaudit.models import FailureMode, Scenario


def load_scenario_file(path: str | Path) -> Scenario:
    with open(path) as f:
        raw = yaml.safe_load(f)
    raw["target_failure_mode"] = FailureMode(raw["target_failure_mode"])
    return Scenario(**raw)


def load_scenario_dir(dir_path: str | Path) -> list[Scenario]:
    dir_path = Path(dir_path)
    return [load_scenario_file(p) for p in sorted(dir_path.glob("*.yaml"))]
