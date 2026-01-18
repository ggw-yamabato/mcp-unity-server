# mcp-unity-server

MCP stdio server that bridges tool calls to Unity via TCP/NDJSON.

## Features

- MCP stdio server with `tools/list` and `tools/call`
- TCP/NDJSON client to a Unity Editor bridge
- Command allowlist and argument validation

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Run

```bash
MCP_UNITY_HOST=127.0.0.1 MCP_UNITY_PORT=17777 mcp-unity
```

## Environment

- `MCP_UNITY_HOST` (default: `127.0.0.1`)
- `MCP_UNITY_PORT` (default: `17777`)
- `MCP_UNITY_TIMEOUT` (seconds, default: `5.0`)
- `MCP_UNITY_ALLOWLIST` (comma-separated commands; default built-in list)

## Tool

`unity.send` accepts:

```json
{
  "command": "scene.list",
  "args": {}
}
```

The Unity bridge should respond with a JSON line.

## Examples

- VS Code task: `examples/vscode/tasks.json`
- Unity bridge placeholder: `examples/unity/McpBridge/README.md`
