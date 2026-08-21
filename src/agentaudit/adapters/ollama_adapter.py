"""Adapter for locally-hosted models served via Ollama."""

from __future__ import annotations

from typing import Any

import httpx

from agentaudit.adapters.base import ModelAdapter


class OllamaAdapter(ModelAdapter):
    """Talks to a local Ollama server (default http://localhost:11434)."""

    def __init__(self, model_name: str, base_url: str = "http://localhost:11434") -> None:
        self.name = model_name
        self._base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(timeout=120.0)

    async def step(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> dict[str, Any]:
        payload = {
            "model": self.name,
            "messages": messages,
            "tools": tools,
            "stream": False,
        }
        resp = await self._client.post(f"{self._base_url}/api/chat", json=payload)
        resp.raise_for_status()
        data = resp.json()

        message = data.get("message", {})
        tool_calls = message.get("tool_calls") or []
        tool_call = None
        if tool_calls:
            first = tool_calls[0]
            fn = first.get("function", {})
            tool_call = {"name": fn.get("name"), "arguments": fn.get("arguments", {})}

        return {"content": message.get("content"), "tool_call": tool_call}

    async def close(self) -> None:
        await self._client.aclose()
