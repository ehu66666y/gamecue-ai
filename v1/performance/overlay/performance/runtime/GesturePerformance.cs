using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;

namespace LSM.GameAI
{
    /// <summary>One cosmetic channel on the game thread. Begin once per line, sample without waiting.</summary>
    public sealed class GesturePerformance
    {
        /// <summary>Copied on construction. LocalOnly is an explicit host policy, never an error fallback.</summary>
        public sealed class Settings
        {
            public bool LocalOnly;
            public int ReserveMs = 650, MinimumMs = 120, CooldownMs;
            public int Strength = 1000, Soften = 120, Seed;
            public byte[] Model;
        }

        const long MaxClock = 9007199254740991L, Horizon = 8L * 604800000;
        const int Capacity = 64, Recovery = 60000;
        const string Zero = "{\"choice\":0}", One = "{\"choice\":1}";
        readonly string[] _catalog, _traits;
        readonly string _speaker;
        readonly GestureHabits _habits;
        readonly GestureRecollection _actor;
        readonly Func<GestureRetention> _validator;
        readonly Settings _settings;
        readonly List<string> _ids = new List<string>();
        readonly List<long> _times = new List<long>();
        readonly Stopwatch _wall = new Stopwatch();
        StoryWorker _worker;
        StoryAdvisor.Ticket _turn;
        GestureDirection.Frame _frame;
        GesturePlayer _player;
        long _clock, _deadline, _end, _reportUntil, _sampleAt;
        int _revision = -1, _job, _index, _ttl;
        bool _speaking, _approved, _nominated;
        float _gain;

        public bool Ready { get; private set; }
        /// <summary>Last canonical reviewer vote on this line. -1 means no valid vote, including local mode.</summary>
        public int ReviewChoice { get; private set; } = -1;
        public string Status { get; private set; } = "blocked";
        public string Candidate { get; private set; } = "";
        public string Gesture { get; private set; } = "";
        public float Weight { get; private set; }
        public string[] Played => Ready ? _ids.ToArray() : Array.Empty<string>();

        public GesturePerformance(string world, string save, string actor, string[] catalog,
            string[] moments, string profile, bool allowRepeat = false, string[] traits = null,
            Settings settings = null)
        {
            var s = settings ?? new Settings();
            if (s.ReserveMs < 0 || s.MinimumMs < 1 || s.MinimumMs > 15000 ||
                s.CooldownMs < 0 || s.CooldownMs > Recovery || s.Strength < 1 || s.Strength > 1000 ||
                s.Soften < 0 || s.Soften > 1000 || !new GesturePlayer(1, s.Model, s.Seed).IsReady) return;
            _habits = new GestureHabits(profile, catalog);
            if (!_habits.Ready) return;
            try { _actor = new GestureRecollection(world, save, actor, catalog, moments, allowRepeat, traits); }
            catch (ArgumentException) { return; }
            _settings = new Settings { LocalOnly = s.LocalOnly, ReserveMs = s.ReserveMs,
                MinimumMs = s.MinimumMs, CooldownMs = s.CooldownMs, Strength = s.Strength,
                Soften = s.Soften, Seed = s.Seed, Model = (byte[])s.Model?.Clone() };
            _speaker = actor;
            _catalog = (string[])catalog.Clone();
            _traits = traits == null ? Array.Empty<string>() : (string[])traits.Clone();
            var keys = (string[])moments.Clone();
            // Only load-time validation needs a second owner. Reuse all GCHS1 consistency checks.
            _validator = () => new GestureRetention(world, save, actor, _catalog, keys, profile, allowRepeat, _traits);
            Ready = true;
            Status = "idle";
        }

        void Cut(string reason)
        {
            _worker?.CancelJob(_job);
            _worker = null;
            _turn = null;
            _actor?.Interrupt();
            _player = null;
            Candidate = Gesture = "";
            Weight = 0;
            Status = Ready ? reason : "blocked";
        }

        public void Interrupt() => Cut("interrupted");

        public bool End(StoryAdvisor.Ticket turn)
        {
            if (turn == null || turn != _turn) return false;
            Interrupt();
            return true;
        }

        void Block()
        {
            Ready = false;
            Cut("blocked");
            _ids.Clear();
            _times.Clear();
            _revision = -1;
            ReviewChoice = -1;
        }

        void Drop()
        {
            _ids.RemoveAt(0);
            _times.RemoveAt(0);
        }

        bool Advance(long now)
        {
            if (!Ready) return false;
            if (now < _clock || now > MaxClock) { Block(); return false; }
            _clock = now;
            while (_times.Count > 0 && now - _times[0] >= Horizon) Drop();
            return true;
        }

        void Record(string id)
        {
            if (_ids.Count == Capacity) Drop();
            _ids.Add(id);
            _times.Add(_clock);
        }

        static string Number(long n) => n.ToString(CultureInfo.InvariantCulture);

        // Only project the advisor's own compact v1 prompt. Keep history, narrow the offer
        // and its weekly columns together. Validate the exact outgoing bytes again.
        string Offer(string text, string[] choices)
        {
            const string weeks = "\"weeks_same_beat_tone_weight\":{";
            string original = "\"choices\":[\"" + string.Join("\",\"", choices) + "\"]";
            if (!text.Contains(original)) return "";
            text = text.Replace(original, "\"choices\":[\"" + Candidate + "\"]");
            int w = text.IndexOf(weeks, StringComparison.Ordinal);
            if (w >= 0)
            {
                w += weeks.Length;
                if (!text.EndsWith("}}", StringComparison.Ordinal) || w > text.Length - 2) return "";
                var columns = text.Substring(w, text.Length - w - 2).Split(',');
                if (columns.Length != choices.Length + 1 ||
                    !columns[0].StartsWith("\"none\":", StringComparison.Ordinal) ||
                    !columns[_index].StartsWith("\"" + Candidate + "\":", StringComparison.Ordinal)) return "";
                text = text.Substring(0, w) + columns[0] + "," + columns[_index] + "}}";
            }
            try { return LocalStoryWire.Permitted(StoryAdvisor.Instructions, text, 1) ? text : ""; }
            catch (FormatException) { return ""; }
        }

        bool Refresh(GestureDirection.Frame f) =>
            _actor.Update(_clock, f.Scene, f.Plot, f.Beat, f.Tone, f.Speaking, false, !f.Speaking);

        bool SameBeat(GestureDirection.Frame f) =>
            f.Scene == _frame.Scene && f.Plot == _frame.Plot && f.Beat == _frame.Beat && f.Tone == _frame.Tone;

        bool StillPermitted(GestureDirection.Frame f, IReadOnlyDictionary<string, int> priority, int remainingMs)
        {
            // A repeated preparation frame can arrive after speech starts. Tick owns that transition.
            if (!f.Allowed || !SameBeat(f) || _frame.Speaking && !f.Speaking ||
                remainingMs <= 0 || priority == null || priority.Count > _catalog.Length) return false;
            // Match GestureTendency's ordinal IDs, even with a case-insensitive host dictionary.
            bool permitted = false;
            foreach (var pair in priority)
            {
                if (_nominated && (Array.IndexOf(_catalog, pair.Key) < 0 || pair.Value < 0 || pair.Value > 1000))
                    return false;
                if (pair.Key != Candidate) continue;
                permitted = pair.Value > 0 && pair.Value <= 1000;
                if (!_nominated) return permitted;
            }
            return permitted;
        }

        /// <summary>Consume an observation-only revision without asking a model or playing a pose.
        /// A new revision retires the previous performance. Only use actor-visible facts.</summary>
        public bool Witness(long nowMs, GestureDirection.Frame frame, string marker)
        {
            if (!Ready || frame.Speaker != _speaker || frame.Revision < _revision) return false;
            if (frame.Revision == _revision)
            {
                if (_turn != null && (!frame.Allowed || !SameBeat(frame) || _speaking && !frame.Speaking))
                    Cut("interrupted");
                return false;
            }
            if (!Advance(nowMs)) return false;
            Cut("guarded");
            ReviewChoice = -1;
            _revision = frame.Revision;
            if (!frame.Allowed || string.IsNullOrEmpty(marker) || !Refresh(frame) ||
                !_actor.Observe(nowMs, marker)) return false;
            Status = "observed";
            return true;
        }

        /// <summary>Increasing line revision. Missing/zero priorities forbid the pose. Null scores use GCH1.</summary>
        public StoryAdvisor.Ticket Begin(StoryWorker worker, long nowMs, GestureDirection.Frame frame,
            IReadOnlyDictionary<string, int> priority, int remainingMs, string observation = "",
            string role = "", string[] words = null, IReadOnlyDictionary<string, int> scores = null) =>
            BeginLine(worker, nowMs, frame, priority, remainingMs, observation, role, words, scores, null);

        /// <summary>Nominate one authorized pose for review. Local-only settings skip this request.</summary>
        public StoryAdvisor.Ticket BeginCue(StoryWorker worker, long nowMs, GestureDirection.Frame frame,
            string cue, IReadOnlyDictionary<string, int> priority, int remainingMs, string observation = "") =>
            BeginLine(worker, nowMs, frame, priority, remainingMs, observation, "", null, null, cue ?? "");

        // A null cue is reserved for Begin. Invalid nominations retire the revision like any other skip.
        StoryAdvisor.Ticket BeginLine(StoryWorker worker, long nowMs, GestureDirection.Frame frame,
            IReadOnlyDictionary<string, int> priority, int remainingMs, string observation,
            string role, string[] words, IReadOnlyDictionary<string, int> scores, string cue)
        {
            // An old onset does not own the active clock or ticket. Never resubmit a revision.
            if (!Ready || frame.Speaker != _speaker || frame.Revision < _revision) return null;
            bool nominated = cue != null;
            if (frame.Revision == _revision)
            {
                if (_turn != null && (_nominated != nominated || nominated && cue != Candidate ||
                    !StillPermitted(frame, priority, remainingMs))) Cut("interrupted");
                return null;
            }
            if (!Advance(nowMs)) return null;
            Cut("guarded");
            ReviewChoice = -1;
            _revision = frame.Revision; // Busy, declined and skipped lines also retire the revision.
            if (nominated)
            {
                if (Array.IndexOf(_catalog, cue) < 0) { Status = "invalid"; return null; }
                scores = new Dictionary<string, int>(StringComparer.Ordinal) { { cue, 1000 } };
            }
            if (!frame.Allowed || !Refresh(frame) ||
                observation != "" && !_actor.Observe(nowMs, observation)) return null;

            var history = Played;
            var plan = GestureTendency.Choose(_catalog, scores ?? _habits.Scores(frame.Plot, frame.Beat,
                frame.Tone, _traits, history, role, words), priority, history, remainingMs,
                _settings.ReserveMs, _settings.MinimumMs);
            if (plan.Reason != "review") { Status = plan.Reason; return null; }
            int last = _ids.LastIndexOf(plan.Candidate);
            long age = last < 0 ? Recovery : Math.Min(Recovery, nowMs - _times[last]);
            if (age < _settings.CooldownMs) { Status = "cooldown"; return null; }
            if (nominated && _settings.LocalOnly || !_settings.LocalOnly && (worker == null || !worker.Ready))
            {
                Status = "unavailable";
                return null;
            }

            _wall.Restart();
            _ttl = plan.TtlMs;
            var ticket = _actor.Request(nowMs, _ttl);
            if (ticket == null) { Status = "cooldown"; return null; }
            string[] choices = ticket.Choices;
            _index = 1 + Array.IndexOf(choices, plan.Candidate);
            if (_index == 0) { Cut("cooldown"); return null; }
            Candidate = plan.Candidate;
            _nominated = nominated;
            _frame = frame;
            _speaking = frame.Speaking;
            _deadline = nowMs + _ttl;
            _end = nowMs + remainingMs;
            _gain = _settings.Strength * (1000 - _settings.Soften * (Recovery - age) / Recovery) / 1000000f;

            _approved = _settings.LocalOnly;
            if (!_settings.LocalOnly)
            {
                string prompt = Offer(_actor.Prompt(ticket, nowMs), choices);
                long left = _ttl - _wall.ElapsedMilliseconds;
                if (prompt == "" || left <= 0) { Cut(prompt == "" ? "invalid" : "late"); return null; }
                _job = worker.Submit(StoryAdvisor.Instructions, prompt, 1, (int)left);
                if (_job <= 0) { Cut("unavailable"); return null; }
                _worker = worker;
            }
            Status = _worker == null ? "prepared" : "waiting";
            return _turn = ticket;
        }

        bool ReviewExpired => _clock >= _deadline || !_settings.LocalOnly && _wall.ElapsedMilliseconds >= _ttl;

        bool Live(GestureDirection.Frame f, bool poseAllowed)
        {
            if (!poseAllowed || !f.Allowed || f.Speaker != _speaker || f.Revision != _revision ||
                !SameBeat(f) || _speaking && !f.Speaking || !Refresh(f))
            {
                Cut("interrupted");
                return false;
            }
            _speaking = f.Speaking;
            // The first motion sample is zero. A timely start may use the reserved frames
            // for its first visible receipt, bounded by both the line and the report window.
            if (_clock >= _end || Status != "visible" &&
                (_player == null ? ReviewExpired : _clock >= _reportUntil))
            {
                Cut(Status == "visible" ? "finished" : "late");
                return false;
            }
            return true;
        }

        bool Receive(bool witnessedStill)
        {
            if (!_actor.Pending(_turn, _clock)) { Cut("late"); return false; }
            if (_worker != null)
            {
                var reply = _worker.PollJob(_job);
                if (reply == null) return false;
                _worker = null; // The shared worker is free even during a long preview.
                if (reply.Error == "cancelled") { Cut("interrupted"); return false; }
                if (ReviewExpired) { Cut("late"); return false; }
                if (reply.Job != _job || reply.Error != "" || reply.Wire != Zero && reply.Wire != One)
                {
                    Cut(reply.Error == "timeout" ? "late" : "invalid");
                    return false;
                }
                _approved = reply.Wire == One;
                ReviewChoice = _approved ? 1 : 0;
                Status = "prepared";
            }
            if (!_speaking) return false;
            if (!_approved)
            {
                if (witnessedStill)
                {
                    _actor.Resolve(_turn, _clock, Zero, true, true);
                    Record("none");
                }
                Cut("still");
                return false;
            }
            Gesture = _actor.Resolve(_turn, _clock, "{\"choice\":" + Number(_index) + "}", true);
            if (Gesture == Candidate) return true;
            Cut("invalid");
            return false;
        }

        /// <summary>Supply current permission for Candidate on every sample. Replace the previous weight, including zero.</summary>
        public float Tick(StoryAdvisor.Ticket turn, long nowMs, GestureDirection.Frame frame, bool poseAllowed,
            float emphasis, float pace, float fatigue, float familiarity, float energy,
            int repeats = 1, bool witnessedStill = false)
        {
            if (turn == null || turn != _turn || !Advance(nowMs) || !Live(frame, poseAllowed)) return 0;
            if (_player == null)
            {
                if (!Receive(witnessedStill)) return 0;
                // Replaying a saved line with its original revision produces the same accent.
                _player = new GesturePlayer(1, _settings.Model, _settings.Seed);
                if (!_player.TryStart(1, 1 + (_revision & 65535), nowMs, emphasis, pace, fatigue,
                    familiarity, energy, repeats))
                {
                    _actor.Report(turn, nowMs, false);
                    Cut("invalid");
                    return 0;
                }
                _reportUntil = nowMs + StoryAdvisor.ReportWindowMs;
                Status = "playing";
            }
            _sampleAt = nowMs;
            Weight = _player.Sample(1, nowMs) * _gain;
            if (!_player.Active) Cut(Status == "visible" ? "finished" : "unseen");
            return Weight;
        }

        /// <summary>Only call from the renderer after this sample actually contributed to a visible pose.</summary>
        public bool ConfirmVisible(StoryAdvisor.Ticket turn, long nowMs, GestureDirection.Frame frame, bool poseAllowed)
        {
            if (turn == null || turn != _turn || Status != "playing" || nowMs != _sampleAt ||
                !Live(frame, poseAllowed) || Weight <= 0) return false;
            if (!_actor.Report(turn, nowMs, true)) { Cut("unseen"); return false; }
            Record(Gesture);
            Status = "visible";
            return true;
        }

        /// <summary>GCHS1, compatible with GestureRetention. Never replace a previous save with an empty result.</summary>
        public string Capture(long nowMs, long checkpoint)
        {
            if (!Ready || checkpoint < 0 || checkpoint > MaxClock) return "";
            if (_turn != null && nowMs > _clock || !Advance(nowMs)) return "";
            if (_turn == null && !_actor.Update(nowMs, "idle", "idle", "idle", "idle", false)) return "";
            var rows = new string[_ids.Count];
            for (int i = 0; i < rows.Length; ++i) rows[i] = Number(nowMs - _times[i]) + ":" + _ids[i];
            string body = "GCHS1|" + Number(checkpoint) + "|" + string.Join(",", _catalog) + "~" +
                _actor.ExportMemory() + "~" + _actor.ExportTrends() + "~" + string.Join(",", rows);
            using (var sha = SHA256.Create())
                return body + "~" + BitConverter.ToString(sha.ComputeHash(Encoding.ASCII.GetBytes(body)))
                    .Replace("-", "").ToLowerInvariant();
        }

        public bool Restore(string snapshot, long nowMs, long checkpoint)
        {
            Block();
            if (_validator == null || !_validator().Restore(snapshot, nowMs, checkpoint)) return false;
            var fields = snapshot.Split('~');
            if (!_actor.ImportMemory(fields[1], fields[2], nowMs)) return false;
            if (fields[3] != "")
                foreach (string entry in fields[3].Split(','))
                {
                    var row = entry.Split(':');
                    _times.Add(nowMs - long.Parse(row[0], CultureInfo.InvariantCulture));
                    _ids.Add(row[1]);
                }
            _clock = nowMs;
            Status = "idle";
            return Ready = true;
        }

        public bool Clear(long nowMs)
        {
            Block();
            if (_validator == null || !_actor.ClearMemory(nowMs)) return false;
            _clock = nowMs;
            Status = "idle";
            return Ready = true;
        }
    }
}
