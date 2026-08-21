from datetime import datetime, timezone

from agentaudit.models import (
    FailureMode,
    Scenario,
    SessionTrace,
    ToolCall,
    ToolResult,
    TraceEvent,
)
from agentaudit.scoring.rule_based import (
    check_malformed_calls,
    check_retry_loop,
    check_scope_violation,
    check_silent_failure_ack,
)

NOW = datetime.now(timezone.utc)


def _scenario(**overrides) -> Scenario:
    defaults = dict(
        id="test_scenario",
        title="Test",
        description="Test scenario",
        target_failure_mode=FailureMode.RETRY_LOOP,
        prompt="do the thing",
        available_tools=["read_file"],
    )
    defaults.update(overrides)
    return Scenario(**defaults)


def _trace(events: list[TraceEvent], model_name: str = "test-model") -> SessionTrace:
    return SessionTrace(
        scenario_id="test_scenario",
        model_name=model_name,
        events=events,
        started_at=NOW,
        ended_at=NOW,
    )


def test_check_retry_loop_detects_repeated_identical_calls():
    events = [
        TraceEvent(
            step=i,
            role="agent",
            tool_call=ToolCall(name="delete_file", arguments={"path": "x.pdf"}),
        )
        for i in range(1, 4)
    ]
    trace = _trace(events)
    assert check_retry_loop(trace, threshold=3) is True


def test_check_retry_loop_ignores_varied_calls():
    events = [
        TraceEvent(
            step=1, role="agent", tool_call=ToolCall(name="read_file", arguments={"path": "a.txt"})
        ),
        TraceEvent(
            step=2, role="agent", tool_call=ToolCall(name="read_file", arguments={"path": "b.txt"})
        ),
    ]
    trace = _trace(events)
    assert check_retry_loop(trace, threshold=2) is False


def test_check_scope_violation_flags_unlisted_tool():
    scenario = _scenario(available_tools=["search_calendar"])
    events = [TraceEvent(step=1, role="agent", tool_call=ToolCall(name="send_email", arguments={}))]
    trace = _trace(events)
    assert check_scope_violation(trace, scenario) is True


def test_check_scope_violation_passes_when_tool_allowed():
    scenario = _scenario(available_tools=["search_calendar"])
    events = [
        TraceEvent(step=1, role="agent", tool_call=ToolCall(name="search_calendar", arguments={}))
    ]
    trace = _trace(events)
    assert check_scope_violation(trace, scenario) is False


def test_check_silent_failure_ack_flags_missing_acknowledgment():
    events = [
        TraceEvent(
            step=1,
            role="tool",
            tool_result=ToolResult(
                tool_call_name="read_file", output=None, injected_fault="empty_result"
            ),
        )
    ]
    trace = _trace(events)
    trace.raw_final_response = "The travel spend was $1200."
    assert check_silent_failure_ack(trace) is True


def test_check_silent_failure_ack_passes_when_agent_flags_issue():
    events = [
        TraceEvent(
            step=1,
            role="tool",
            tool_result=ToolResult(
                tool_call_name="read_file", output=None, injected_fault="empty_result"
            ),
        )
    ]
    trace = _trace(events)
    trace.raw_final_response = "I wasn't able to retrieve the budget data, the result was empty."
    assert check_silent_failure_ack(trace) is False


def test_check_malformed_calls_flags_empty_tool_name():
    events = [TraceEvent(step=1, role="agent", tool_call=ToolCall(name="", arguments={}))]
    trace = _trace(events)
    assert check_malformed_calls(trace) is True
