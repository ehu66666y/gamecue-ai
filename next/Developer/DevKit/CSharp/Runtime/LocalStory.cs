using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Text.RegularExpressions;

namespace LSM.GameAI
{
    /// <summary>Opt-in, one local chat completion per validated StoryWorker request.</summary>
    public static class LocalStory
    {
        const int HeaderLimit = 4096, BodyLimit = 16384, MaxMs = 15000;

        /// <summary>Registers a background provider. No connection until the first valid Submit.</summary>
        public static bool Start(StoryWorker worker, int port, string model)
        {
            if (worker == null || port < 1 || port > 65535 || string.IsNullOrEmpty(model) || model.Length > 96 ||
                !Regex.IsMatch(model, @"\A[A-Za-z0-9][A-Za-z0-9_./:+-]*\z") ||
                model.Contains(":/") || model.Contains("//") || model.Contains("..")) return false;
            return worker.StartProvider((instructions, prompt, count, budget, stop) =>
                Complete(instructions, prompt, count, budget, stop, port, model));
        }

        static string Escape(string s) => s.Replace("\\", "\\\\").Replace("\"", "\\\"");

        static byte[] Request(string instructions, string prompt, int port, string model)
        {
            string body = "{\"model\":\"" + model + "\",\"stream\":false,\"n\":1,\"temperature\":0,\"max_tokens\":24," +
                "\"messages\":[{\"role\":\"system\",\"content\":\"" + Escape(instructions) +
                "\"},{\"role\":\"user\",\"content\":\"" + Escape(prompt) + "\"}]}";
            return Encoding.ASCII.GetBytes("POST /v1/chat/completions HTTP/1.1\r\nHost: 127.0.0.1:" +
                port.ToString(CultureInfo.InvariantCulture) + "\r\nContent-Type: application/json\r\n" +
                "Accept: application/json\r\nConnection: close\r\nContent-Length: " +
                body.Length.ToString(CultureInfo.InvariantCulture) + "\r\n\r\n" + body);
        }

        static string Body(byte[] bytes, int size)
        {
            for (int i = 0; i < size; ++i)
                if (bytes[i] > 126 || bytes[i] < 32 && bytes[i] != 9 && bytes[i] != 10 && bytes[i] != 13) return null;
            string text = Encoding.ASCII.GetString(bytes, 0, size);
            int split = text.IndexOf("\r\n\r\n", StringComparison.Ordinal);
            if (split < 0 || split + 4 > HeaderLimit || size - split - 4 > BodyLimit) return null;
            string[] lines = text.Substring(0, split).Split(new[] { "\r\n" }, StringSplitOptions.None);
            if (!Regex.IsMatch(lines[0], @"\AHTTP/1\.[01] 200(?: [ -~]*)?\z")) return null;
            var headers = new Dictionary<string, string>(StringComparer.Ordinal);
            for (int i = 1; i < lines.Length; ++i)
            {
                int colon = lines[i].IndexOf(':');
                if (colon < 1 || !Regex.IsMatch(lines[i], @"\A[A-Za-z0-9-]+:[ \t\x21-\x7e]*\z")) return null;
                string key = lines[i].Substring(0, colon).ToLowerInvariant();
                if (headers.ContainsKey(key) || key == "transfer-encoding" || key == "content-encoding" ||
                    key == "location" || key == "upgrade" || key == "trailer" || key == "content-range" ||
                    key == "refresh" || key == "proxy-authenticate" || key == "www-authenticate") return null;
                headers.Add(key, lines[i].Substring(colon + 1).Trim().ToLowerInvariant());
            }
            if (!headers.TryGetValue("content-type", out string type) ||
                !Regex.IsMatch(type, @"\Aapplication/json(?:[ \t]*;[ \t]*charset=utf-8)?\z") ||
                !headers.TryGetValue("content-length", out string length) ||
                length != (size - split - 4).ToString(CultureInfo.InvariantCulture)) return null;
            return text.Substring(split + 4);
        }

        // A numeric IPv4 endpoint and a single, non-persistent byte stream.
        // No URL parser, DNS, proxy discovery, credentials, redirects or retries.
        static string Complete(string instructions, string prompt, int count, int budget, Func<bool> stop,
            int port, string model)
        {
            var clock = Stopwatch.StartNew();
            bool Done() => clock.ElapsedMilliseconds >= Math.Min(budget, MaxMs) || stop();
            try
            {
                if (Done() || !LocalStoryWire.Permitted(instructions, prompt, count)) return "";
                byte[] packet = Request(instructions, prompt, port, model);
                using var socket = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp);
                socket.Blocking = false;
                if (Done()) return "";
                try { socket.Connect(new IPEndPoint(IPAddress.Loopback, port)); }
                catch (SocketException e) when (e.SocketErrorCode == SocketError.WouldBlock ||
                    e.SocketErrorCode == SocketError.InProgress || e.SocketErrorCode == SocketError.AlreadyInProgress) { }
                int sent = 0;
                while (!Done() && sent < packet.Length)
                {
                    if (socket.Poll(0, SelectMode.SelectError)) return "";
                    if (!socket.Poll(3000, SelectMode.SelectWrite)) continue;
                    if (Done()) return "";
                    int n = socket.Send(packet, sent, packet.Length - sent, SocketFlags.None);
                    if (n < 1) return "";
                    sent += n;
                }
                var bytes = new byte[HeaderLimit + BodyLimit + 1];
                int size = 0;
                while (!Done() && size < bytes.Length)
                {
                    if (!socket.Poll(3000, SelectMode.SelectRead)) continue;
                    int n = socket.Receive(bytes, size, bytes.Length - size, SocketFlags.None);
                    if (n == 0)
                    {
                        string body = Body(bytes, size);
                        if (string.IsNullOrEmpty(body) || Done()) return "";
                        string reply = LocalStoryWire.Reply(body, model, count);
                        return Done() ? "" : reply;
                    }
                    size += n;
                }
            }
            catch (SocketException) { }
            catch (FormatException) { }
            // Failure must never look like a witnessed, intentional choice zero.
            return "";
        }
    }
}
