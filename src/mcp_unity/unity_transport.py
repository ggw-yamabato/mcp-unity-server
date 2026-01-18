"""TCP/NDJSON transport to a Unity editor bridge."""

from __future__ import annotations

import json
import os
import socket
from typing import Any

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 17777
DEFAULT_TIMEOUT = 5.0


def _load_host_port() -> tuple[str, int]:
    host = os.getenv("MCP_UNITY_HOST", DEFAULT_HOST)
    port_str = os.getenv("MCP_UNITY_PORT", str(DEFAULT_PORT))
    try:
        port = int(port_str)
    except ValueError as exc:
        raise ValueError("MCP_UNITY_PORT must be an integer") from exc
    return host, port


def send_command(command: str, args: dict[str, Any]) -> dict[str, Any]:
    host, port = _load_host_port()
    payload = {"command": command, "args": args}
    data = (json.dumps(payload) + "\n").encode("utf-8")

    timeout = float(os.getenv("MCP_UNITY_TIMEOUT", str(DEFAULT_TIMEOUT)))
    with socket.create_connection((host, port), timeout=timeout) as sock:
        sock.sendall(data)
        sock.shutdown(socket.SHUT_WR)

        buffer = b""
        while True:
            chunk = sock.recv(4096)
            if not chunk:
                break
            buffer += chunk
            if b"\n" in buffer:
                break

    line = buffer.split(b"\n", 1)[0].decode("utf-8").strip()
    if not line:
        return {"ok": False, "error": "empty response"}

    try:
        response = json.loads(line)
    except json.JSONDecodeError:
        return {"ok": False, "error": "non-json response", "raw": line}

    return response
