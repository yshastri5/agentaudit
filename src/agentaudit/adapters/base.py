"""Adapter interface: every model under test implements this so the harness
can run identical scenarios against local and hosted models interchangeably."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class ModelAdapter(ABC):
    """Common interface for any agent/model the harness can evaluate.

    Implementations translate the harness's tool-calling protocol into
    whatever wire format the target model/provider expects, and translate
    responses back into a normalized (content, tool_call) pair.
    """

    name: str

    @abstractmethod
    async def step(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Send the current conversation + tool schema, get the next agent action.

        Returns a dict with keys:
          - "content": str | None  (assistant text, if any)
          - "tool_call": {"name": str, "arguments": dict} | None
        """
        raise NotImplementedError

    async def close(self) -> None:
        """Optional cleanup hook (closing HTTP clients, etc.)."""
        return None
