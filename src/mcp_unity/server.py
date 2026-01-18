import asyncio
import json
import sys
from typing import Any, Optional

UNITY_HOST = "127.0.0.1"
UNITY_PORT = 17777


def _write(obj: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


async def unity_call(
    method: str, params: Optional[dict[str, Any]] = None
) -> dict[str, Any]:
    req = {"method": method}
    if params:
        req.update(params)

    reader, writer = await asyncio.open_connection(UNITY_HOST, UNITY_PORT)
    writer.write((json.dumps(req, ensure_ascii=False) + "\n").encode("utf-8"))
    await writer.drain()

    line = await reader.readline()
    writer.close()
    try:
        await writer.wait_closed()
    except Exception:
        pass

    if not line:
        return {"ok": False, "error": "No response from Unity bridge", "payload": "{}"}

    try:
        return json.loads(line.decode("utf-8"))
    except Exception as ex:
        return {
            "ok": False,
            "error": f"Invalid JSON from Unity bridge: {ex}",
            "payload": "{}",
        }


def tools_list() -> dict[str, Any]:
    return {
        "tools": [
            {
                "name": "unity.ping",
                "description": "Ping Unity Editor bridge (localhost).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "unity.refresh_assets",
                "description": "Run AssetDatabase.Refresh() in Unity Editor.",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "unity.get_editor_state",
                "description": "Get editor state (isCompiling/isPlaying).",
                "inputSchema": {"type": "object", "properties": {}},
            },
            {
                "name": "unity.compile_check",
                "description": "Wait for compilation and return errors/warnings from buffered logs.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "timeoutMs": {"type": "integer", "minimum": 1000, "maximum": 600000},
                    },
                },
            },
            {
                "name": "unity.get_console",
                "description": "Get recent console entries from buffered logs.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "level": {"type": "string", "enum": ["all", "error", "warning"]},
                        "maxEntries": {"type": "integer", "minimum": 1, "maximum": 200},
                    },
                },
            },
        ]
    }


async def tools_call(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    mapping = {
        "unity.ping": ("ping", {}),
        "unity.refresh_assets": ("refresh_assets", {}),
        "unity.get_editor_state": ("get_editor_state", {}),
        "unity.compile_check": ("compile_check", {}),
        "unity.get_console": ("get_console", {}),
    }

    if name not in mapping:
        return {
            "content": [{"type": "text", "text": f"Tool not allowed: {name}"}],
            "isError": True,
        }

    unity_method, _ = mapping[name]
    params = dict(arguments or {})

    if name == "unity.compile_check":
        timeout = params.get("timeoutMs")
        if timeout is not None and (
            not isinstance(timeout, int) or timeout < 1000 or timeout > 600000
        ):
            return {
                "content": [{"type": "text", "text": "timeoutMs must be int 1000..600000"}],
                "isError": True,
            }

    if name == "unity.get_console":
        level = params.get("level", "all")
        if level not in ("all", "error", "warning"):
            return {
                "content": [{"type": "text", "text": "level must be all/error/warning"}],
                "isError": True,
            }
        max_entries = params.get("maxEntries", 50)
        if not isinstance(max_entries, int) or max_entries < 1 or max_entries > 200:
            return {
                "content": [{"type": "text", "text": "maxEntries must be int 1..200"}],
                "isError": True,
            }

    unity_resp = await unity_call(unity_method, params)

    if not unity_resp.get("ok", False):
        err = unity_resp.get("error", "Unknown error")
        return {
            "content": [{"type": "text", "text": f"Unity error: {err}"}],
            "isError": True,
        }

    payload_text = unity_resp.get("payload", "{}")
    return {"content": [{"type": "text", "text": payload_text}], "isError": False}


async def main() -> None:
    reader = asyncio.StreamReader()
    protocol = asyncio.StreamReaderProtocol(reader)
    await asyncio.get_running_loop().connect_read_pipe(lambda: protocol, sys.stdin)

    while True:
        line = await reader.readline()
        if not line:
            break

        try:
            msg = json.loads(line.decode("utf-8"))
        except Exception:
            continue

        msg_id = msg.get("id")
        method = msg.get("method")
        params = msg.get("params") or {}

        if method == "tools/list":
            result = tools_list()
            _write({"id": msg_id, "result": result})
            continue

        if method == "tools/call":
            name = params.get("name", "")
            arguments = params.get("arguments") or {}
            result = await tools_call(name, arguments)
            _write({"id": msg_id, "result": result})
            continue

        _write({"id": msg_id, "error": {"message": f"Unsupported method: {method}"}})


if __name__ == "__main__":
    asyncio.run(main())
