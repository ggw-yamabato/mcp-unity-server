#nullable enable

using System;
using System.Collections.Generic;
using UnityEngine;

namespace McpBridge
{
    internal static class McpLogBuffer
    {
        private const int MaxEntries = 500;
        private static readonly object Gate = new object();
        private static readonly List<LogEntry> Entries = new List<LogEntry>(MaxEntries);

        internal readonly struct LogEntry
        {
            public LogEntry(DateTime utc, LogType type, string message, string stackTrace)
            {
                Utc = utc;
                Type = type;
                Message = message;
                StackTrace = stackTrace;
            }

            public DateTime Utc { get; }
            public LogType Type { get; }
            public string Message { get; }
            public string StackTrace { get; }
        }

        public static void Append(string message, string stackTrace, LogType type)
        {
            lock (Gate)
            {
                if (Entries.Count >= MaxEntries)
                {
                    Entries.RemoveAt(0);
                }

                Entries.Add(new LogEntry(DateTime.UtcNow, type, message ?? string.Empty, stackTrace ?? string.Empty));
            }
        }

        public static LogEntry[] Snapshot()
        {
            lock (Gate)
            {
                return Entries.ToArray();
            }
        }
    }
}
