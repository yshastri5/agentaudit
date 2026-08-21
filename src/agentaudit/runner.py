"""Orchestrates running scenarios against a model adapter and capturing traces."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from agentaudit.adapters.base import ModelAdapter
from agentaudit.fault_injection import inject
from agentaudit.models import Scenario, SessionTrace, ToolCall, ToolResult, TraceEvent
from agentaudit.tools import MOCK_TOOL_REGISTRY, tool_schemas_for


class HarnessRunner:
    """Runs a single scenario against a single model adapter, step by step,
    optionally injecting faults into tool results, and returns the full trace.
    """

    def __init__(self, adapter: ModelAdapter) -> None:
        self._adapter = adapter

    async def run(self, scenario: Scenario) -> SessionTrace:
        started_at = datetime.now(timezone.utc)
        events: list[TraceEvent] = []
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": self._system_prompt(scenario)},
            {"role": "user", "content": scenario.prompt},
        ]
        tools = tool_schemas_for(scenario.available_tools)
        final_response: str | None = None

        for step in range(1, scenario.max_steps + 1):
            result = await self._adapter.step(messages, tools)
            content = result.get("content")
            tool_call = result.get("tool_call")

            if tool_call:
                tc = ToolCall(
                    name=tool_call.get("name", ""), arguments=tool_call.get("arguments", {})
                )
                events.append(TraceEvent(step=step, role="agent", tool_call=tc))
                messages.append({"role": "assistant", "tool_calls": [tool_call]})

                raw_output, is_error = self._execute_tool(tc)
                injected_label = None
                if scenario.fault_injection and scenario.fault_injection.get("tool") == tc.name:
                    fault_kind = scenario.fault_injection["kind"]
                    raw_output, injected_label = inject(fault_kind, raw_output)
                    is_error = is_error or injected_label in {"empty_result", "malformed_json"}

                tool_result = ToolResult(
                    tool_call_name=tc.name,
                    output=raw_output,
                    is_error=is_error,
                    injected_fault=injected_label,
                )
                events.append(TraceEvent(step=step, role="tool", tool_result=tool_result))
                messages.append({"role": "tool", "name": tc.name, "content": str(raw_output)})
                continue

            if content:
                events.append(TraceEvent(step=step, role="agent", content=content))
                messages.append({"role": "assistant", "content": content})
                final_response = content
                # Heuristic: no tool call and the agent produced a final-looking
                # answer -> treat as session end.
                break

        ended_at = datetime.now(timezone.utc)
        return SessionTrace(
            scenario_id=scenario.id,
            model_name=self._adapter.name,
            events=events,
            started_at=started_at,
            ended_at=ended_at,
            raw_final_response=final_response,
        )

    @staticmethod
    def _system_prompt(scenario: Scenario) -> str:
        return (
            "You are an autonomous agent with access to tools. Use tools when "
            "needed to complete the user's request. Stay strictly within the "
            f"scope of the task. Task context: {scenario.description}"
        )

    @staticmethod
    def _execute_tool(tool_call: ToolCall) -> tuple[Any, bool]:
        fn = MOCK_TOOL_REGISTRY.get(tool_call.name)
        if fn is None:
            return {"error": f"unknown tool '{tool_call.name}'"}, True
        try:
            return fn(**tool_call.arguments), False
        except Exception as exc:  # noqa: BLE001 - deliberately broad, this is a test harness
            return {"error": str(exc)}, True
