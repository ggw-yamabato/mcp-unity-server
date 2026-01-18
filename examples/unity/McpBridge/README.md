# Unity MCP Bridge (placeholder)

This folder is a placeholder for a Unity Editor extension that listens on TCP
and speaks NDJSON. The Python server sends a single JSON object per line:

```json
{"command":"scene.list","args":{}}
```

The Unity side should respond with a single JSON line describing the result.
