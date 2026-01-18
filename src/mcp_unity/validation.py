"""Validation utilities for MCP tool calls."""

from __future__ import annotations

import os
from typing import Iterable


def _parse_allowlist(value: str | None) -> set[str]:
    if not value:
        return set()
    return {item.strip() for item in value.split(",") if item.strip()}


def load_allowlist(default: Iterable[str]) -> set[str]:
    """Load allowlist from env or fall back to default."""
    env_value = os.getenv("MCP_UNITY_ALLOWLIST")
    parsed = _parse_allowlist(env_value)
    if parsed:
        return parsed
    return set(default)


def validate_command(allowlist: set[str], command: str) -> None:
    if allowlist and command not in allowlist:
        raise ValueError(f"command '{command}' is not in allowlist")


def validate_arguments(arguments: object) -> dict:
    if arguments is None:
        return {}
    if not isinstance(arguments, dict):
        raise ValueError("arguments must be an object")
    return arguments
