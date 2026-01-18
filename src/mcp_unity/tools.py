"""Tool definitions and dispatch for MCP."""

from __future__ import annotations

from typing import Any

from .unity_transport import send_command
from .validation import load_allowlist, validate_arguments, validate_command

DEFAULT_ALLOWLIST = {"ping", "scene.list", "scene.open", "game.play", "game.stop"}

TOOLS = [
    {
        "name": "unity.send",
        "description": "Send a command to Unity over TCP/NDJSON.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "command": {"type": "string"},
                "args": {"type": "object"},
            },
            "required": ["command"],
        },
    }
]


class ToolDispatcher:
    def __init__(self) -> None:
        self.allowlist = load_allowlist(DEFAULT_ALLOWLIST)

    def list_tools(self) -> dict[str, Any]:
        return {"tools": TOOLS}

    def call_tool(self, name: str, arguments: object) -> dict[str, Any]:
        if name != "unity.send":
            raise ValueError(f"unknown tool '{name}'")

        args = validate_arguments(arguments)
        command = args.get("command")
        if not isinstance(command, str) or not command:
            raise ValueError("command must be a non-empty string")

        validate_command(self.allowlist, command)
        payload_args = args.get("args")
        if payload_args is None:
            payload_args = {}
        if not isinstance(payload_args, dict):
            raise ValueError("args must be an object")

        return send_command(command, payload_args)
