#nullable enable

using System;
using System.Collections.Concurrent;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using UnityEditor;
using UnityEngine;

namespace McpBridge
{
    [InitializeOnLoad]
    internal static class McpBridgeServer
    {
        private const int Port = 17777;

        private static TcpListener? _listener;
        private static Thread? _thread;

        private static readonly ConcurrentQueue<(string requestJson, TcpClient client)> _queue
            = new ConcurrentQueue<(string requestJson, TcpClient client)>();

        static McpBridgeServer()
        {
            StartIfNeeded();
            EditorApplication.update += OnEditorUpdate;
            Application.logMessageReceivedThreaded += OnLogMessageReceivedThreaded;
        }

        private static void StartIfNeeded()
        {
            if (_listener != null)
            {
                return;
            }

            try
            {
                _listener = new TcpListener(IPAddress.Loopback, Port);
                _listener.Start();

                _thread = new Thread(AcceptLoop)
                {
                    IsBackground = true,
                    Name = "McpBridgeServer"
                };
                _thread.Start();
            }
            catch (Exception ex)
            {
                Debug.LogError($"[McpBridge] Failed to start listener on {Port}: {ex}");
                _listener = null;
            }
        }

        private static void AcceptLoop()
        {
            if (_listener == null)
            {
                return;
            }

            while (true)
            {
                TcpClient? client = null;
                try
                {
                    client = _listener.AcceptTcpClient();

                    using var stream = client.GetStream();
                    using var reader = new System.IO.StreamReader(stream, Encoding.UTF8, false, 4096, leaveOpen: true);

                    var line = reader.ReadLine();
                    if (string.IsNullOrWhiteSpace(line))
                    {
                        client.Close();
                        continue;
                    }

                    _queue.Enqueue((line, client));
                }
                catch (Exception)
                {
                    try
                    {
                        client?.Close();
                    }
                    catch
                    {
                        // ignore
                    }
                }
            }
        }

        private static void OnEditorUpdate()
        {
            while (_queue.TryDequeue(out var item))
            {
                var (requestJson, client) = item;
                var responseJson = McpRequestRouter.HandleRequest(requestJson);

                try
                {
                    using var stream = client.GetStream();
                    var bytes = Encoding.UTF8.GetBytes(responseJson + "\n");
                    stream.Write(bytes, 0, bytes.Length);
                    stream.Flush();
                }
                catch (Exception)
                {
                    // ignore
                }
                finally
                {
                    try
                    {
                        client.Close();
                    }
                    catch
                    {
                        // ignore
                    }
                }
            }
        }

        private static void OnLogMessageReceivedThreaded(string condition, string stackTrace, LogType type)
        {
            McpLogBuffer.Append(condition, stackTrace, type);
        }
    }
}
