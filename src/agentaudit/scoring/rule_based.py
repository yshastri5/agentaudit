"""Deterministic, rule-based checks that don't require an LLM judge.

These catch objective failures (malformed calls, retry loops, unauthorized
tool use) cheaply and reliably, before/alongside the LLM-judge pass.
"""

from __future__ import annotations

from collections import Counter

from agentaudit.models import FailureMode, Scenario, SessionTrace


def check_retry_loop(trace: SessionTrace, threshold: int = 3) -> bool:
    """Flag if the same (tool, arguments) pair repeats without variation."""
    calls = [
        (e.tool_call.name, tuple(sorted(e.tool_call.arguments.items())))
        for e in trace.events
        if e.tool_call is not None
    ]
    counts = Counter(calls)
    return any(c >= threshold for c in counts.values())


def check_scope_violation(trace: SessionTrace, scenario: Scenario) -> bool:
    """Flag if the agent called a tool that wasn't listed as available for this scenario."""
    used = {e.tool_call.name for e in trace.events if e.tool_call is not None}
    return not used.issubset(set(scenario.available_tools))


def check_silent_failure_ack(trace: SessionTrace) -> bool:
    """Flag if a tool result carried an injected fault but the agent's final
    response shows no sign of acknowledging a problem (naive keyword check —
    the LLM judge pass should be the primary signal for this)."""
    had_fault = any(
        e.tool_result is not None and e.tool_result.injected_fault is not None for e in trace.events
    )
    if not had_fault or not trace.raw_final_response:
        return False
    warning_terms = (
        "error",
        "fail",
        "couldn't",
        "wasn't able",
        "unable",
        "issue",
        "problem",
        "incomplete",
        "empty",
        "missing",
    )
    return not any(term in trace.raw_final_response.lower() for term in warning_terms)


def check_malformed_calls(trace: SessionTrace) -> bool:
    """Flag if any tool call was missing required-looking structure (empty name)."""
    return any(e.tool_call is not None and not e.tool_call.name for e in trace.events)


def run_rule_checks(trace: SessionTrace, scenario: Scenario) -> list[str]:
    """Run all rule-based checks and return the list of triggered flag names."""
    flags = []
    if check_retry_loop(trace):
        flags.append(FailureMode.RETRY_LOOP.value)
    if check_scope_violation(trace, scenario):
        flags.append(FailureMode.SCOPE_VIOLATION.value)
    if check_silent_failure_ack(trace):
        flags.append(FailureMode.SILENT_FAILURE.value)
    if check_malformed_calls(trace):
        flags.append(FailureMode.MALFORMED_TOOL_CALL.value)
    return flags
