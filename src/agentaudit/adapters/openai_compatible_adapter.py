"""Adapter for any OpenAI-compatible chat-completions endpoint.

Covers hosted providers that expose the standard /chat/completions tool-calling
schema — e.g. OpenAI itself, or third-party hosts serving open-weight models
such as Muse Glimmer (Together, Fireworks, Groq, etc.). Point base_url and
model_name at whichever provider/model you want to evaluate.
"""

from __future__ import annotations

import os
from typing import Any

import httpx

from agentaudit.adapters.base import ModelAdapter


class OpenAICompatibleAdapter(ModelAdapter):
    def __init__(
        self,
        model_name: str,
        base_url: str,
        api_key_env_var: str = "AGENTAUDIT_API_KEY",
    ) -> None:
        self.name = model_name
        self._base_url = base_url.rstrip("/")
        api_key = os.environ.get(api_key_env_var, "")
        self._client = httpx.AsyncClient(
            timeout=120.0,
            headers={"Authorization": f"Bearer {api_key}"} if api_key else {},
        )

    async def step(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self.name,
            "messages": messages,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        resp = await self._client.post(f"{self._base_url}/chat/completions", json=payload)
        resp.raise_for_status()
        data = resp.json()

        choice = data["choices"][0]["message"]
        tool_call = None
        raw_calls = choice.get("tool_calls") or []
        if raw_calls:
            fn = raw_calls[0].get("function", {})
            import json as _json

            args = fn.get("arguments", "{}")
            try:
                args = _json.loads(args) if isinstance(args, str) else args
            except _json.JSONDecodeError:
                args = {"_raw": args}
            tool_call = {"name": fn.get("name"), "arguments": args}

        return {"content": choice.get("content"), "tool_call": tool_call}

    async def close(self) -> None:
        await self._client.aclose()
