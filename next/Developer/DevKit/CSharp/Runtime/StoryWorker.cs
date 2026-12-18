using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Tasks;

namespace LSM.GameAI
{
    /// <summary>Optional single-flight story transport. The host owns tickets and permission.</summary>
    public sealed class StoryWorker : IDisposable
    {
        public sealed class Reply
        {
            public int Job { get; }
            public string Wire { get; }
            public string Error { get; }
            public long ElapsedMs { get; }

            internal Reply(int job, string wire, string error, long elapsed)
            {
                Job = job;
                Wire = wire;
                Error = error;
                ElapsedMs = elapsed;
            }
        }

        /// <summary>Bound all I/O and respect shouldStop. Never touch engine objects from this callback.</summary>
        public delegate string Provider(string instructions, string prompt, int count, int timeoutMs,
            Func<bool> shouldStop);

        sealed class Request
        {
            public int Job, Count;
            public long Started, Deadline;
            public string Instructions, Prompt;
            public Reply Result(string wire, string error) => new Reply(Job, wire, error, Now - Started);
        }

        static readonly Stopwatch Clock = Stopwatch.StartNew();
        static long Now => Clock.ElapsedMilliseconds;
        static readonly CultureInfo Invariant = CultureInfo.InvariantCulture;
        readonly object _gate = new object();
        Thread _worker;
        int _next;
        bool _loaded, _closing, _running;
        string _error = "";
        Request _pending;
        Reply _reply;
        volatile Process _process;
        string _buffer = "";

        public bool Ready { get { lock (_gate) return _loaded && !_closing && !_running && _pending == null; } }
        public bool Busy { get { lock (_gate) return _pending != null; } }
        public string Error { get { lock (_gate) return _error; } }

        /// <summary>Start once. Optionally pin a trusted executable SHA-256 in the game.</summary>
        public bool Start(string directory, string expectedSha256 = "")
        {
            if (!RuntimeInformation.IsOSPlatform(OSPlatform.Windows) || !Environment.Is64BitOperatingSystem ||
                string.IsNullOrEmpty(directory) || directory.Length < 3 ||
                directory[1] != ':' || (directory[2] != '\\' && directory[2] != '/')) return false;
            return Launch(() => Run(directory, expectedSha256, null));
        }

        public bool StartProvider(Provider provider) =>
            provider != null && Launch(() => Run(null, null, provider));

        bool Launch(ThreadStart run)
        {
            lock (_gate)
            {
                if (_worker != null || _closing) return false;
                try
                {
                    _worker = new Thread(run) { IsBackground = true, Name = "GameCue story" };
                    _worker.Start();
                    return true;
                }
                catch (Exception)
                {
                    _worker = null;
                    _error = "launch";
                    return false;
                }
            }
        }

        static bool Printable(string s, int limit)
        {
            if (string.IsNullOrEmpty(s) || s.Length > limit) return false;
            foreach (var c in s)
                if (c < ' ' || c > '~' || c == '<' || c == '>') return false;
            return true;
        }

        public int Submit(string instructions, string prompt, int count, int timeoutMs = 5000)
        {
            if (count < 1 || count > 8 || timeoutMs < 1 || timeoutMs > 30000 ||
                !Printable(instructions, 2048) || !Printable(prompt, 4096)) return 0;
            lock (_gate)
            {
                if (!_loaded || _closing || _running || _pending != null || _next == int.MaxValue) return 0;
                long start = Now;
                _pending = new Request { Job = ++_next, Count = count, Instructions = instructions,
                    Prompt = prompt, Started = start, Deadline = start + timeoutMs };
                Monitor.Pulse(_gate);
                return _pending.Job;
            }
        }

        public Reply Poll()
        {
            lock (_gate)
            {
                var result = _reply;
                if (_pending != null && Now >= _pending.Deadline) result = _pending.Result("", "timeout");
                if (result != null) { _pending = null; _reply = null; }
                return result;
            }
        }

        public void Cancel()
        {
            lock (_gate) { _pending = null; _reply = null; }
        }

        public void Close()
        {
            lock (_gate)
            {
                if (_closing) return;
                _closing = true;
                _pending = null;
                _reply = null;
                Monitor.Pulse(_gate);
            }
            if (_worker != null && _worker != Thread.CurrentThread && !_worker.Join(250))
                Kill(_process);
        }

        public void Dispose() => Close();

        bool Stopped(Request request)
        {
            lock (_gate) return _closing || _pending != request || Now >= request.Deadline;
        }

        bool Closed { get { lock (_gate) return _closing; } }

        void Run(string directory, string seal, Provider provider)
        {
            try
            {
                var failure = provider == null ? Open(directory, seal) : "";
                lock (_gate)
                {
                    _error = failure;
                    _loaded = failure.Length == 0;
                }
                while (failure.Length == 0)
                {
                    Request request;
                    lock (_gate)
                    {
                        while (!_closing && (_pending == null || _reply != null)) Monitor.Wait(_gate);
                        if (_closing) break;
                        _running = true;
                        request = _pending;
                    }
                    Reply result = Invoke(request, provider);
                    lock (_gate)
                    {
                        _running = false;
                        if (_pending == request) _reply = result;
                    }
                }
            }
            catch (Exception)
            {
                lock (_gate)
                {
                    if (!_closing)
                    {
                        _error = _loaded ? "transport" : "load";
                        if (_pending != null) _reply = _pending.Result("", _error);
                    }
                    _loaded = _running = false;
                }
            }
            finally { Shutdown(); }
        }

        Reply Invoke(Request request, Provider provider)
        {
            if (Stopped(request)) return request.Result("", "timeout");
            int budget = (int)Math.Max(1L, request.Deadline - Now);
            string wire;
            if (provider != null)
            {
                try
                {
                    wire = provider(request.Instructions, request.Prompt, request.Count, budget,
                                    () => Stopped(request));
                }
                catch (Exception) { return request.Result("", "provider"); }
            }
            else
            {
                Send(string.Format(Invariant, "{0}\t{1}\t{2}\t{3}\t{4}\n", request.Job, request.Count,
                                   budget, request.Instructions, request.Prompt));
                wire = Receive(request, request.Deadline);
                if (wire == "timeout" || wire == "inference") return request.Result("", wire);
            }
            if (wire != null && wire.Length <= 64)
                for (int i = 0; i <= request.Count; ++i)
                    if (wire == "{\"choice\":" + i.ToString(Invariant) + "}") return request.Result(wire, "");
            return request.Result("", "invalid");
        }

        string Open(string directory, string seal)
        {
            string file = Path.Combine(directory, "StoryWorker.exe");
            if (!File.Exists(file)) return "missing";
            if (string.IsNullOrEmpty(seal))
            {
                string record = Path.Combine(directory, "StoryWorker.sha256");
                if (!File.Exists(record) || new FileInfo(record).Length > 66) return "checksum";
                seal = File.ReadAllText(record).Trim();
            }
            using (var stream = File.OpenRead(file))
            using (var sha = SHA256.Create())
            using (var parent = Process.GetCurrentProcess())
            {
                if (stream.Length > 16777216) return "checksum";
                string actual = BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "");
                if (!string.Equals(actual, seal, StringComparison.OrdinalIgnoreCase)) return "checksum";
                if (Closed) return "closed";
                _process = Process.Start(new ProcessStartInfo
                {
                    FileName = file, Arguments = parent.Id.ToString(Invariant),
                    UseShellExecute = false, CreateNoWindow = true,
                    // Mono may otherwise insert a UTF-8 BOM before the first
                    // ASCII protocol frame on a UTF-8 console, even on BaseStream.
                    StandardInputEncoding = Encoding.ASCII,
                    RedirectStandardInput = true, RedirectStandardOutput = true
                });
            }
            string result = Receive(null, Now + 15000);
            return result == "ready" ? "" : result == "fail\tassets" ? "assets" : "load";
        }

        void Send(string line)
        {
            var data = Encoding.ASCII.GetBytes(line);
            Stream input = _process.StandardInput.BaseStream;
            input.Write(data, 0, data.Length);
            input.Flush();
        }

        // Read a bounded frame. A cancellation drains both a racing reply and the
        // acknowledgement before the channel can accept the next job.
        string Receive(Request request, long deadline)
        {
            bool draining = false;
            var bytes = new byte[64];
            Task<int> read = null;
            while (!Closed)
            {
                long now = Now;
                if (request != null && !draining && Stopped(request))
                {
                    Send("cancel\n");
                    draining = true;
                    deadline = Now + 750;
                }
                if (now >= deadline) throw new TimeoutException();
                int end = _buffer.IndexOf('\n');
                if (end < 0)
                {
                    if (read == null) read = _process.StandardOutput.BaseStream.ReadAsync(bytes, 0, bytes.Length);
                    if (!read.Wait(3)) continue;
                    if (read.Result <= 0) throw new EndOfStreamException();
                    _buffer += Encoding.ASCII.GetString(bytes, 0, read.Result);
                    read = null;
                    if (_buffer.Length > 128) throw new InvalidDataException();
                    continue;
                }
                var line = _buffer.Substring(0, end);
                _buffer = _buffer.Substring(end + 1);
                if (request == null) return line;
                if (draining && line == "cancelled") return "timeout";
                string prefix = request.Job.ToString(Invariant) + "\t";
                if (!line.StartsWith(prefix, StringComparison.Ordinal)) throw new InvalidDataException();
                if (!draining) return line.Substring(prefix.Length);
            }
            return "timeout";
        }

        static void Kill(Process process)
        {
            try { if (process != null && !process.HasExited) process.Kill(); }
            catch (Exception) { /* Process exited between the status and the request. */ }
        }

        void Shutdown()
        {
            Process child = _process;
            if (child == null) return;
            try
            {
                if (!child.HasExited)
                {
                    Send("stop\n");
                    if (!child.WaitForExit(8)) Kill(child);
                }
            }
            catch (Exception) { Kill(child); }
            finally { child.Dispose(); _process = null; }
        }
    }
}
