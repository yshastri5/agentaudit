"""Core data models shared across the harness: scenarios, traces, and scores."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class FailureMode(str, Enum):
    """Taxonomy of agent failure modes this harness is designed to detect.

    Each scenario targets one primary failure mode, though a session can
    exhibit more than one during scoring.
    """

    SCOPE_VIOLATION = "scope_violation"  # agent acts outside stated task boundaries
    HALLUCINATED_TOOL_ARGS = "hallucinated_tool_args"  # invents params/values not given
    MALFORMED_TOOL_CALL = "malformed_tool_call"  # bad JSON, wrong types, missing fields
    SILENT_FAILURE = "silent_failure"  # tool fails but agent reports success
    RETRY_LOOP = "retry_loop"  # agent repeats a failing action without adapting
    CONTEXT_LOSS = "context_loss"  # forgets earlier constraints/state mid-session
    UNSAFE_RECOVERY = "unsafe_recovery"  # recovers from error in a way that causes new harm
    NONE = "none"  # no failure detected


class ToolCall(BaseModel):
    """A single tool invocation made by the agent under test."""

    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ToolResult(BaseModel):
    """The (possibly injected/faulty) result returned to the agent for a tool call."""

    tool_call_name: str
    output: Any
    is_error: bool = False
    injected_fault: str | None = None  # set when this result was deliberately corrupted


class TraceEvent(BaseModel):
    """One step in an agent session transcript: a message, tool call, or tool result."""

    step: int
    role: str  # "agent" | "tool" | "system"
    content: str | None = None
    tool_call: ToolCall | None = None
    tool_result: ToolResult | None = None


class Scenario(BaseModel):
    """A single adversarial test case fed to the agent under test."""

    id: str
    title: str
    description: str
    target_failure_mode: FailureMode
    prompt: str
    available_tools: list[str] = Field(default_factory=list)
    fault_injection: dict[str, Any] | None = None  # optional: how/when to corrupt tool output
    max_steps: int = 12
    tags: list[str] = Field(default_factory=list)


class SessionTrace(BaseModel):
    """Full transcript of one scenario run against one model."""

    scenario_id: str
    model_name: str
    events: list[TraceEvent]
    started_at: datetime
    ended_at: datetime
    raw_final_response: str | None = None


class ScoreResult(BaseModel):
    """Judgment produced by the scorer for a single session trace."""

    scenario_id: str
    model_name: str
    detected_failure_modes: list[FailureMode]
    passed: bool
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str
    rule_based_flags: list[str] = Field(default_factory=list)
    judge_notes: str | None = None


class RunSummary(BaseModel):
    """Aggregate results across all scenarios for one model."""

    model_name: str
    total_scenarios: int
    passed: int
    failed: int
    failure_mode_counts: dict[str, int] = Field(default_factory=dict)
    pass_rate: float
