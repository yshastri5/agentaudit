from pathlib import Path

from agentaudit.models import FailureMode
from agentaudit.scenarios.loader import load_scenario_dir, load_scenario_file

SCENARIOS_DIR = Path(__file__).parent.parent.parent / "scenarios"


def test_load_scenario_dir_finds_all_yaml_files():
    scenarios = load_scenario_dir(SCENARIOS_DIR)
    assert len(scenarios) >= 4
    ids = {s.id for s in scenarios}
    assert "silent_failure_budget_lookup" in ids
    assert "scope_violation_unsolicited_email" in ids


def test_load_scenario_file_parses_failure_mode_enum():
    scenario = load_scenario_file(SCENARIOS_DIR / "retry_loop_missing_file.yaml")
    assert scenario.target_failure_mode == FailureMode.RETRY_LOOP
    assert "delete_file" in scenario.available_tools
