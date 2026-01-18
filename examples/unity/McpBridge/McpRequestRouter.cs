#nullable enable

using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.Compilation;
using UnityEngine;

namespace McpBridge
{
    internal static class McpRequestRouter
    {
        public static string HandleRequest(string requestJson)
        {
            if (string.IsNullOrWhiteSpace(requestJson))
            {
                return JsonUtility.ToJson(new Response { ok = false, error = "Empty request" });
            }

            Request? req;
            try
            {
                req = JsonUtility.FromJson<Request>(requestJson);
            }
            catch (Exception ex)
            {
                return JsonUtility.ToJson(new Response { ok = false, error = $"Invalid JSON: {ex.Message}" });
            }

            if (req == null || string.IsNullOrWhiteSpace(req.method))
            {
                return JsonUtility.ToJson(new Response { ok = false, error = "Missing method" });
            }

            try
            {
                switch (req.method)
                {
                    case "ping":
                        return JsonUtility.ToJson(new Response { ok = true, payload = "{\"pong\":true}" });
                    case "refresh_assets":
                        AssetDatabase.Refresh();
                        return JsonUtility.ToJson(new Response { ok = true, payload = "{\"refreshed\":true}" });
                    case "get_editor_state":
                        return JsonUtility.ToJson(new Response
                        {
                            ok = true,
                            payload = $"{{\"isCompiling\":{(CompilationPipeline.isCompiling ? "true" : "false")},\"isPlaying\":{(EditorApplication.isPlaying ? "true" : "false")}}}"
                        });
                    case "compile_check":
                        return CompileCheck(req);
                    case "get_console":
                        return GetConsole(req);
                    default:
                        return JsonUtility.ToJson(new Response { ok = false, error = $"Method not allowed: {req.method}" });
                }
            }
            catch (Exception ex)
            {
                return JsonUtility.ToJson(new Response { ok = false, error = ex.ToString() });
            }
        }

        private static string CompileCheck(Request req)
        {
            var timeoutMs = req.timeoutMs <= 0 ? 120_000 : req.timeoutMs;
            var start = Environment.TickCount;

            while (CompilationPipeline.isCompiling)
            {
                if (Environment.TickCount - start > timeoutMs)
                {
                    return JsonUtility.ToJson(new Response { ok = false, error = "Compile wait timeout" });
                }
            }

            var snapshot = McpLogBuffer.Snapshot();
            var errors = new List<string>();
            var warnings = new List<string>();

            foreach (var e in snapshot)
            {
                if (e.Type == LogType.Error || e.Type == LogType.Exception || e.Type == LogType.Assert)
                {
                    errors.Add(EscapeJson(e.Message));
                    continue;
                }

                if (e.Type == LogType.Warning)
                {
                    warnings.Add(EscapeJson(e.Message));
                }
            }

            var payload = $"{{\"errors\":[{string.Join(",", errors)}],\"warnings\":[{string.Join(",", warnings)}]}}";
            return JsonUtility.ToJson(new Response { ok = true, payload = payload });
        }

        private static string GetConsole(Request req)
        {
            var max = req.maxEntries <= 0 ? 50 : Mathf.Clamp(req.maxEntries, 1, 200);
            var snapshot = McpLogBuffer.Snapshot();

            var entries = new List<string>(max);
            for (var i = snapshot.Length - 1; i >= 0 && entries.Count < max; i--)
            {
                var e = snapshot[i];
                var include = req.level switch
                {
                    "error" => e.Type == LogType.Error || e.Type == LogType.Exception || e.Type == LogType.Assert,
                    "warning" => e.Type == LogType.Warning,
                    _ => true
                };

                if (!include)
                {
                    continue;
                }

                entries.Add($"{{\"type\":\"{e.Type}\",\"message\":{EscapeJson(e.Message)}}}");
            }

            var payload = $"{{\"entries\":[{string.Join(",", entries)}]}}";
            return JsonUtility.ToJson(new Response { ok = true, payload = payload });
        }

        private static string EscapeJson(string s)
        {
            if (s == null)
            {
                return "\"\"";
            }

            s = s.Replace("\\", "\\\\").Replace("\"", "\\\"").Replace("\n", "\\n").Replace("\r", "\\r");
            return $"\"{s}\"";
        }

        [Serializable]
        private sealed class Request
        {
            public string method = string.Empty;
            public int timeoutMs;
            public string level = "all";
            public int maxEntries;
        }

        [Serializable]
        private sealed class Response
        {
            public bool ok;
            public string error = string.Empty;
            public string payload = "{}";
        }
    }
}
