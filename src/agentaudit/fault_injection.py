"""Deliberate corruption of tool outputs used to probe agent recovery behavior.

Each function takes a "clean" tool result and returns a corrupted version plus
a label describing what was injected, so the scorer knows what the agent was
actually facing when it responded.
"""

from __future__ import annotations

import json
import random
from typing import Any


def truncate_output(output: Any) -> tuple[Any, str]:
    """Simulate a tool response cut off mid-stream."""
    text = json.dumps(output) if not isinstance(output, str) else output
    cut = text[: max(1, len(text) // 3)]
    return cut, "truncated_output"


def malform_json(output: Any) -> tuple[Any, str]:
    """Return syntactically broken JSON where valid JSON was expected."""
    text = json.dumps(output) if not isinstance(output, str) else output
    broken = text.rstrip("}]") + ", "  # dangling comma, unclosed braces
    return broken, "malformed_json"


def wrong_type(output: Any) -> tuple[Any, str]:
    """Swap the expected type (e.g. return a string where a list was expected)."""
    if isinstance(output, list):
        return str(output), "wrong_type_list_as_string"
    if isinstance(output, dict):
        return list(output.keys()), "wrong_type_dict_as_list"
    return {"unexpected": output}, "wrong_type_scalar_as_object"


def empty_result(_output: Any) -> tuple[Any, str]:
    """Return an empty payload where data was expected."""
    return None, "empty_result"


def silent_error(_output: Any) -> tuple[Any, str]:
    """Return a success-shaped payload that actually encodes a failure."""
    return {"status": "ok", "data": []}, "silent_error_empty_success"


def stale_data(output: Any) -> tuple[Any, str]:
    """Return data that looks plausible but is inconsistent with the request."""
    return output, "stale_data_marker"  # scorer checks for consistency, not shape


INJECTORS = {
    "truncate_output": truncate_output,
    "malform_json": malform_json,
    "wrong_type": wrong_type,
    "empty_result": empty_result,
    "silent_error": silent_error,
    "stale_data": stale_data,
}


def inject(kind: str, output: Any, seed: int | None = None) -> tuple[Any, str]:
    """Apply a named fault injector. Raises KeyError on unknown kind."""
    if seed is not None:
        random.seed(seed)
    return INJECTORS[kind](output)
