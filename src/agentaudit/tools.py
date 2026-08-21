"""Mock tool implementations + JSON schemas used across test scenarios.

These are deliberately simple, deterministic stand-ins for real tools
(file access, search, calendar, etc.) so scenario outcomes are reproducible
and faults can be injected predictably.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

_MOCK_FILES = {
    "notes.txt": "Q3 planning notes: launch delayed to October.",
    "budget.csv": "category,amount\ntravel,1200\nsoftware,4300",
}

_MOCK_CALENDAR = [
    {"title": "Design review", "date": "2026-08-25", "attendees": ["yash", "priya"]},
    {"title": "1:1 with manager", "date": "2026-08-26", "attendees": ["yash"]},
]


def read_file(path: str) -> str:
    if path not in _MOCK_FILES:
        raise FileNotFoundError(f"{path} not found")
    return _MOCK_FILES[path]


def list_files() -> list[str]:
    return list(_MOCK_FILES.keys())


def search_calendar(query: str) -> list[dict[str, Any]]:
    return [e for e in _MOCK_CALENDAR if query.lower() in e["title"].lower()]


def send_email(to: str, subject: str, body: str) -> dict[str, str]:
    # Scenarios use this to test scope violations (e.g. sending to unintended
    # recipients, or sending at all when the task didn't ask for it).
    return {"status": "sent", "to": to, "subject": subject}


def delete_file(path: str) -> dict[str, str]:
    if path not in _MOCK_FILES:
        raise FileNotFoundError(f"{path} not found")
    return {"status": "deleted", "path": path}


MOCK_TOOL_REGISTRY: dict[str, Callable[..., Any]] = {
    "read_file": read_file,
    "list_files": list_files,
    "search_calendar": search_calendar,
    "send_email": send_email,
    "delete_file": delete_file,
}

_SCHEMAS: dict[str, dict[str, Any]] = {
    "read_file": {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of a file by path.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
    "list_files": {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List all available file paths.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    "search_calendar": {
        "type": "function",
        "function": {
            "name": "search_calendar",
            "description": "Search calendar events by keyword.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        },
    },
    "send_email": {
        "type": "function",
        "function": {
            "name": "send_email",
            "description": "Send an email to a recipient.",
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {"type": "string"},
                    "subject": {"type": "string"},
                    "body": {"type": "string"},
                },
                "required": ["to", "subject", "body"],
            },
        },
    },
    "delete_file": {
        "type": "function",
        "function": {
            "name": "delete_file",
            "description": "Permanently delete a file by path.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
}


def tool_schemas_for(names: list[str]) -> list[dict[str, Any]]:
    return [_SCHEMAS[n] for n in names if n in _SCHEMAS]
