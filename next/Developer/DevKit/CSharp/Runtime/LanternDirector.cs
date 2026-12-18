using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;

namespace LSM.GameAI
{
    /// <summary>One model per queue. Only the host thread touches the FIFO and actor tickets.</summary>
    public sealed class StoryQueue : IDisposable
    {
        public const int Capacity = 8; // Includes the one job in flight.
        static readonly Stopwatch Wall = Stopwatch.StartNew();

        sealed class Entry
        {
            public LanternDirector Owner;
            public StoryAdvisor.Ticket Ticket;
            public long Deadline;
            public int Job;
        }

        readonly List<Entry> _entries = new List<Entry>(Capacity);
        readonly StoryWorker _worker;
        readonly bool _owned;
        readonly Task _afterShutdown;
        Action _launch;
        string _error = "";
        Task _closing;

        /// <summary>Use the previous queue's CloseAsync task to serialize rapid scene changes.</summary>
        public StoryQueue(string directory, string expectedSha256, Task afterShutdown = null)
        {
            _worker = new StoryWorker();
            _owned = true;
            _afterShutdown = afterShutdown ?? Task.CompletedTask;
            _launch = () => { if (!_worker.Start(directory, expectedSha256)) _error = "launch"; };
            StartWhenReady();
        }

        /// <summary>Opt in to a trusted local chat server. Registration alone sends no request.</summary>
        public StoryQueue(int localPort, string model, Task afterShutdown = null)
        {
            _worker = new StoryWorker();
            _owned = true;
            _afterShutdown = afterShutdown ?? Task.CompletedTask;
            _launch = () => { if (!LocalStory.Start(_worker, localPort, model)) _error = "local_config"; };
            StartWhenReady();
        }

        /// <summary>Use a stateless provider. Only the individual ticket may supply actor history.</summary>
        public StoryQueue(StoryWorker.Provider provider)
        {
            _worker = new StoryWorker();
            _owned = true;
            if (!_worker.StartProvider(provider)) _error = "launch";
        }

        // The direct single-actor overload leaves the caller's exclusive worker open.
        internal StoryQueue(StoryWorker worker) { _worker = worker; }

        void StartWhenReady()
        {
            if (_launch == null || !_afterShutdown.IsCompleted) return;
            if (_afterShutdown.Status != TaskStatus.RanToCompletion) _error = "shutdown";
            else _launch();
            _launch = null;
        }

        public bool Ready { get { StartWhenReady(); return _error.Length == 0 && _worker.Ready; } }
        public string Error => _error.Length != 0 ? _error : _worker.Error;
        public int Count => _entries.Count;

        internal int Position(LanternDirector owner, StoryAdvisor.Ticket ticket)
        {
            for (int i = 0; i < _entries.Count; ++i)
                if (_entries[i].Owner == owner && _entries[i].Ticket == ticket) return i + 1;
            return 0;
        }

        void Remove(int index)
        {
            if (_entries[index].Job != 0) _worker.Cancel();
            _entries.RemoveAt(index);
        }

        internal void Cancel(LanternDirector owner, StoryAdvisor.Ticket ticket)
        {
            int slot = Position(owner, ticket);
            if (slot != 0) Remove(slot - 1);
        }

        void Expire(long wall)
        {
            // Even if a host stops ticking an actor without cancelling, the cast can recover.
            for (int i = _entries.Count - 1; i >= 0; --i)
                if (wall >= _entries[i].Deadline) Remove(i);
        }

        internal bool Enqueue(LanternDirector owner, StoryAdvisor.Ticket ticket, long nowMs)
        {
            long wall = Wall.ElapsedMilliseconds;
            Expire(wall);
            // Replacements go to the tail, even when they supersede the currently running request.
            for (int i = 0; i < _entries.Count; ++i)
                if (_entries[i].Owner == owner) { Remove(i); break; }
            if (_entries.Count == Capacity || nowMs >= ticket.ExpiresMs) return false;
            _entries.Add(new Entry { Owner = owner, Ticket = ticket,
                Deadline = wall + (ticket.ExpiresMs - nowMs) });
            return true;
        }

        internal StoryWorker.Reply Poll(LanternDirector owner, StoryAdvisor.Ticket ticket, long nowMs,
            out string failure)
        {
            failure = "";
            long wall = Wall.ElapsedMilliseconds;
            Expire(wall);
            int position = Position(owner, ticket);
            if (position == 0 || nowMs >= ticket.ExpiresMs) { failure = "timeout"; return null; }
            // Only this owner's fresh permission and clock can dispatch its request.
            if (position != 1) return null;
            Entry head = _entries[0];
            if (head.Job == 0)
            {
                if (!Ready) return null;
                int budget = (int)Math.Min(head.Deadline - wall, ticket.ExpiresMs - nowMs);
                // The queue never owns a history. Ask the original actor on its dispatch frame.
                string prompt = owner.Prompt(ticket, nowMs);
                if (prompt.Length == 0) { failure = "ticket"; return null; }
                head.Job = _worker.Submit(StoryAdvisor.Instructions, prompt, ticket.Choices.Length, budget);
                if (head.Job == 0) failure = "submit";
                return null;
            }
            var reply = _worker.Poll();
            if (reply == null) return null;
            _entries.RemoveAt(0);
            if (reply.Job != head.Job) { failure = "job"; return null; }
            return reply;
        }

        /// <summary>Cancel immediately on the host thread. Only the background task joins the worker.</summary>
        public Task CloseAsync()
        {
            if (_closing != null) return _closing;
            _error = "closed";
            while (_entries.Count != 0) Remove(_entries.Count - 1);
            if (_launch != null)
            {
                _launch = null;
                return _closing = _afterShutdown;
            }
            return _closing = _owned ? Task.Run(_worker.Close) : Task.CompletedTask;
        }

        public void Dispose() => CloseAsync().GetAwaiter().GetResult();
    }

    /// <summary>One actor on the host thread. A queue can serve multiple independent actors.</summary>
    public sealed class LanternDirector
    {
        public enum Phase
        {
            Idle, Waiting, Queued, Lifting, Raised, Still, Guarded, Interrupted,
            Late, Unseen, Invalid, Unavailable, AwaitingStill
        }

        /// <summary>Authored story markers and five delivery controls. Never pass dialogue text.</summary>
        public readonly struct Beat
        {
            public readonly string Speaker, Scene, Plot, Id, Tone, Observation;
            public readonly float Emphasis, Pace, Fatigue, Familiarity, Energy;
            public readonly int DurationMs, AccentMs, ExpiryMs;

            public Beat(string speaker, string scene, string plot, string id, string tone,
                float emphasis, float pace, float fatigue, float familiarity, float energy,
                int durationMs = 4100, int accentMs = 910, int expiryMs = 2350, string observation = null)
            {
                Speaker = speaker;
                Scene = scene;
                Plot = plot;
                Id = id;
                Tone = tone;
                Emphasis = emphasis;
                Pace = pace;
                Fatigue = fatigue;
                Familiarity = familiarity;
                Energy = energy;
                DurationMs = durationMs;
                AccentMs = accentMs;
                ExpiryMs = expiryMs;
                Observation = observation;
            }

            static bool Unit(float x) => x >= 0 && x <= 1;
            internal bool Valid => AccentMs >= 0 && AccentMs < ExpiryMs && ExpiryMs <= 15000 &&
                ExpiryMs <= DurationMs && Unit(Emphasis) && Unit(Pace) && Unit(Fatigue) &&
                Unit(Familiarity) && Unit(Energy);
        }

        public const float VisibleWeight = 0.024f;
        const string Still = "{\"choice\":0}";
        const string Divider = "\n~trends~\n";
        readonly GestureRecollection _advisor;
        readonly string _emptyTrends;
        readonly bool _requireStillReceipt;
        readonly Func<GestureRecollection> _migrationReader;
        readonly int _seed;
        GesturePlayer _finger;
        static readonly object HandleLock = new object();
        static int _lastHandle;
        StoryQueue _queue;
        StoryAdvisor.Ticket _ticket;
        StoryWorker.Reply _answer;
        Beat _beat;
        long _start, _sampleAt;
        int _sequence;

        public string Actor { get; }
        public Phase Status { get; private set; }
        public int ActiveBeat { get; private set; }
        public int QueuePosition => _queue?.Position(this, _ticket) ?? 0;
        public float Weight { get; private set; }
        public long ReplyMs { get; private set; } = -1;
        public string Error { get; private set; } = "";
        public bool WeeklyTrendsEnabled => _emptyTrends.Length != 0;

        /// <summary>Original short-history contract. An approved zero resolves at the accent.</summary>
        public LanternDirector(string world, string save, string actor, string[] traits, int seed = 17)
            : this(world, save, actor, traits, seed, Array.Empty<string>())
        {
            _requireStillReceipt = false;
        }

        /// <summary>The host witnesses both motion and stillness. Supply up to eight beat/tone pairs.</summary>
        public LanternDirector(string world, string save, string actor, string[] traits, int seed,
            string[] moments, bool rememberWeekly = true)
        {
            Actor = actor;
            _requireStillReceipt = true;
            var gestures = new[] { "index_raise" };
            _advisor = new GestureRecollection(world, save, actor, gestures, moments, traits: traits);
            if (!rememberWeekly && moments.Length != 0)
            {
                // Validate a saved pair against its original schema before dropping the weekly half.
                var schema = (string[])moments.Clone();
                _migrationReader = () => new GestureRecollection(world, save, actor, gestures, schema);
                _advisor = new GestureRecollection(world, save, actor, gestures, Array.Empty<string>(), traits: traits);
            }
            _emptyTrends = _advisor.ExportTrends();
            _seed = seed;
            ResetPoseClock();
        }

        // A save can rebase onto an earlier clock. Keep the public handle guard across resets.
        void ResetPoseClock()
        {
            _finger = new GesturePlayer(1, seed: _seed);
            _sequence = 0;
        }

        void Cut(Phase phase, string error = "")
        {
            _queue?.Cancel(this, _ticket);
            _queue = null;
            ActiveBeat = 0;
            _ticket = null;
            _answer = null;
            _advisor.Interrupt();
            _finger.Stop();
            Weight = 0;
            Status = phase;
            Error = error;
        }

        public void Stop() => Cut(Phase.Interrupted);

        /// <summary>Use the handle returned by Speak so a delayed end event cannot cut a new line.</summary>
        public bool EndLine(int handle)
        {
            if (handle == 0 || handle != ActiveBeat) return false;
            Stop();
            return true;
        }

        bool Refresh(long nowMs) => _advisor.Update(nowMs, _beat.Scene, _beat.Plot, _beat.Id, _beat.Tone);

        internal string Prompt(StoryAdvisor.Ticket ticket, long nowMs) =>
            ticket == _ticket && Status == Phase.Waiting ? _advisor.Prompt(ticket, nowMs) : "";

        /// <summary>Single actor only. Keep this worker exclusive for the duration of the beat.</summary>
        public int Speak(long nowMs, StoryWorker worker, Beat beat, bool allowed = true) =>
            SpeakQueued(nowMs, worker == null ? null : new StoryQueue(worker), beat, allowed);

        /// <summary>Start speech independently. Zero means no optional work was scheduled.</summary>
        public int SpeakQueued(long nowMs, StoryQueue queue, Beat beat, bool allowed = true)
        {
            Stop();
            ReplyMs = -1;
            if (!allowed || beat.Speaker != Actor) return 0;
            _beat = beat;
            if (queue == null || queue.Error.Length != 0)
            {
                Cut(Phase.Unavailable, queue?.Error ?? "disabled");
                return 0;
            }
            if (!beat.Valid || _sequence == int.MaxValue || !_finger.IsReady || !Refresh(nowMs) ||
                beat.Observation != null && !_advisor.Observe(nowMs, beat.Observation))
            {
                Cut(Phase.Invalid);
                return 0;
            }
            _ticket = _advisor.Request(nowMs, beat.ExpiryMs);
            if (_ticket == null)
            {
                Cut(Phase.Guarded);
                return 0;
            }
            if (!queue.Enqueue(this, _ticket, nowMs)) { Cut(Phase.Guarded, "queue_full"); return 0; }
            _queue = queue;
            // Handles cross actor and save boundaries. The gesture seed sequence remains actor-local.
            lock (HandleLock)
                if (_lastHandle < int.MaxValue) ActiveBeat = ++_lastHandle;
            if (ActiveBeat == 0) { Cut(Phase.Invalid, "handles"); return 0; }
            ++_sequence;
            _start = nowMs;
            Status = Phase.Waiting;
            Tick(nowMs, true);
            return ActiveBeat;
        }

        void Poll(long nowMs, long age)
        {
            if (!_advisor.Pending(_ticket, nowMs)) { Cut(Phase.Late); return; }
            if (_queue.Error.Length != 0) { Cut(Phase.Unavailable, _queue.Error); return; }
            if (_answer == null)
            {
                var reply = _queue.Poll(this, _ticket, nowMs, out string failure);
                if (failure.Length != 0)
                {
                    Cut(failure == "timeout" ? Phase.Late : Phase.Unavailable, failure);
                    return;
                }
                if (reply == null) return;
                ReplyMs = reply.ElapsedMs;
                if (reply.Error.Length != 0)
                {
                    Cut(reply.Error == "timeout" ? Phase.Late : Phase.Invalid, reply.Error);
                    return;
                }
                _answer = reply;
                Status = Phase.Queued;
            }
            if (age < _beat.AccentMs) return;
            string wire = _answer.Wire;
            _answer = null;
            if (wire == Still && _requireStillReceipt)
            {
                // Resolve would record a deliberate zero. Wait until the host has seen this line.
                Status = Phase.AwaitingStill;
                return;
            }
            string id = _advisor.Resolve(_ticket, nowMs, wire, hostAllows: true);
            if (id != "index_raise")
            {
                Cut(wire == Still ? Phase.Still : Phase.Invalid);
                return;
            }
            if (!_finger.TryStart(_finger.Revision, _sequence, nowMs, _beat.Emphasis, _beat.Pace,
                _beat.Fatigue, _beat.Familiarity, _beat.Energy))
            {
                _advisor.Report(_ticket, nowMs, false);
                Cut(Phase.Invalid);
                return;
            }
            Status = Phase.Lifting;
        }

        /// <summary>Call once after checking live permission and the rig. A veto cuts even queued work.</summary>
        public float Tick(long nowMs, bool allowed)
        {
            if (ActiveBeat == 0) return 0;
            if (!allowed) { Stop(); return 0; }
            if (_queue.Error.Length != 0) { Cut(Phase.Unavailable, _queue.Error); return 0; }
            if (!Refresh(nowMs)) { Cut(Phase.Invalid); return 0; }
            long age = nowMs - _start;
            if (age >= _beat.DurationMs || nowMs >= _ticket.ExpiresMs &&
                (Status == Phase.Lifting || Status == Phase.AwaitingStill))
            {
                Cut(Status == Phase.Raised ? Phase.Raised : Phase.Late);
                return 0;
            }
            if (Status == Phase.Waiting || Status == Phase.Queued) Poll(nowMs, age);
            if (Status == Phase.AwaitingStill) { _sampleAt = nowMs; return 0; }
            if (Status != Phase.Lifting && Status != Phase.Raised) return 0;
            _sampleAt = nowMs;
            Weight = _finger.Sample(_finger.Revision, nowMs);
            if (!_finger.Active)
            {
                if (Status == Phase.Lifting) _advisor.Report(_ticket, nowMs, false);
                Cut(Status == Phase.Raised ? Phase.Raised : Phase.Unseen);
            }
            return Weight;
        }

        /// <summary>Call on the first visible contribution, with the original handle and this frame's clock.</summary>
        public bool ConfirmVisible(int handle, long nowMs)
        {
            if (handle != ActiveBeat || Status != Phase.Lifting || _sampleAt != nowMs ||
                Weight <= VisibleWeight || _queue.Error.Length != 0) return false;
            if (!_advisor.Report(_ticket, nowMs, true)) { Cut(Phase.Invalid); return false; }
            Status = Phase.Raised;
            return true;
        }

        /// <summary>Witness a visible speaking frame with an explicit model zero and no lift.</summary>
        public bool ConfirmStill(int handle, long nowMs)
        {
            if (handle == 0 || handle != ActiveBeat || Status != Phase.AwaitingStill ||
                _sampleAt != nowMs || _queue.Error.Length != 0 || !_advisor.Pending(_ticket, nowMs)) return false;
            _advisor.Resolve(_ticket, nowMs, Still, hostAllows: true, witnessedStill: true);
            Cut(Phase.Still);
            return true;
        }

        /// <summary>Diagnostic only. Read on demand at the last accepted clock, never as permission.</summary>
        public int WeeklyReceipts
        {
            get
            {
                if (!WeeklyTrendsEnabled) return 0;
                var rows = _advisor.ExportTrends().Split('\n');
                int total = 0;
                for (int i = 2; i < rows.Length; ++i)
                {
                    var counts = rows[i].Split('|');
                    for (int j = 1; j < counts.Length; ++j) total += int.Parse(counts[j], CultureInfo.InvariantCulture);
                }
                return total;
            }
        }

        static string Digest(string text)
        {
            using var hash = SHA256.Create();
            return BitConverter.ToString(hash.ComputeHash(Encoding.ASCII.GetBytes(text))).Replace("-", "").ToLowerInvariant();
        }

        // Godot's L1/L2 envelope detects accidental damage. The game still owns save authentication.
        bool Unpack(string snapshot, out string recent, out string trends)
        {
            recent = snapshot;
            trends = _emptyTrends;
            if (snapshot == null || snapshot.Length > 8192 + 68 + Divider.Length + 4096) return false;
            if (snapshot.StartsWith("GCM1|", StringComparison.Ordinal)) return true;
            bool pair = snapshot.StartsWith("L2 ", StringComparison.Ordinal);
            if (!pair && !snapshot.StartsWith("L1 ", StringComparison.Ordinal) ||
                snapshot.Length < 69 || snapshot[67] != '\n') return false;
            foreach (char c in snapshot) if (c != '\n' && (c < ' ' || c > '~')) return false;
            string body = snapshot.Substring(68);
            if (snapshot.Substring(3, 64) != Digest(body)) return false;
            int split = body.IndexOf(Divider, StringComparison.Ordinal);
            if (pair != (split >= 0)) return false;
            if (!pair) { recent = body; return true; }
            recent = body.Substring(0, split);
            trends = body.Substring(split + Divider.Length);
            if (trends.Length == 0) return false;
            if (_migrationReader != null)
            {
                if (!_migrationReader().ImportMemory(recent, trends, 0)) return false;
                trends = "";
            }
            return true;
        }

        // Snapshots belong to the host. An invalid import blocks advice until reload or clear.
        public string ExportMemory(long nowMs)
        {
            Cut(Phase.Idle);
            if (_advisor.Update(nowMs, "idle", "idle", "idle", "idle", speaking: false))
            {
                string recent = _advisor.ExportMemory();
                if (!WeeklyTrendsEnabled) return recent;
                string body = recent + Divider + _advisor.ExportTrends();
                return "L2 " + Digest(body) + "\n" + body;
            }
            Status = Phase.Invalid;
            return "";
        }

        public bool ImportMemory(string snapshot, long nowMs)
        {
            Cut(Phase.Idle);
            bool valid = Unpack(snapshot, out string recent, out string trends);
            // Even a bad envelope must revoke old work and block new advice until recovery.
            if (_advisor.ImportMemory(valid ? recent : null, valid ? trends : null, nowMs))
            { ResetPoseClock(); return true; }
            Status = Phase.Invalid;
            return false;
        }

        public bool ClearMemory(long nowMs)
        {
            Cut(Phase.Idle);
            if (_advisor.ClearMemory(nowMs)) { ResetPoseClock(); return true; }
            Status = Phase.Invalid;
            return false;
        }

        public string MemorySummary() => _advisor.MemorySummary();
    }
}
