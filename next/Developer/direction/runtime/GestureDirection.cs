using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;

namespace LSM.GameAI
{
    /// <summary>One actor on the game thread. Borrow a ready StoryWorker for one question.</summary>
    public sealed class GestureDirection
    {
        public readonly struct Frame
        {
            public readonly string Speaker, Scene, Plot, Beat, Tone;
            public readonly int Revision;
            public readonly bool Allowed, Speaking;

            public Frame(string speaker, string scene, string plot, string beat, string tone,
                int revision, bool allowed, bool speaking)
            {
                Speaker = speaker;
                Scene = scene;
                Plot = plot;
                Beat = beat;
                Tone = tone;
                Revision = revision;
                Allowed = allowed;
                Speaking = speaking;
            }
        }

        const string Choices = "\"choices\":[", Habits = "\"habits\":[{";
        const string Weeks = "\"weeks_same_beat_tone_weight\":{";
        readonly GestureRecollection _actor;
        readonly string _speaker;
        readonly string[] _catalog;
        readonly byte[] _model;
        readonly int _seed;
        readonly Stopwatch _wall = new Stopwatch();
        GesturePlayer _player;
        StoryWorker _worker;
        StoryAdvisor.Ticket _turn;
        Frame _frame;
        int _job, _ttl;
        long _sampleAt, _deadlineMs, _receiptUntil;
        string[] _original, _offered;
        string _answer;
        bool _speaking;

        public string Status { get; private set; } = "idle";
        public string Gesture { get; private set; } = "";
        public float Weight { get; private set; }

        public GestureDirection(string world, string save, string actor, string[] catalog,
            string[] moments, bool allowRepeat = false, string[] traits = null,
            byte[] model = null, int seed = 0)
        {
            _actor = new GestureRecollection(world, save, actor, catalog, moments, allowRepeat, traits);
            _catalog = (string[])catalog.Clone();
            _speaker = actor;
            _model = model == null ? null : (byte[])model.Clone();
            _seed = seed;
            _player = new GesturePlayer(1, _model, _seed);
        }

        // null delegates the full eligible set. A supplied map offers at most one positive ID.
        string[] Select(IReadOnlyDictionary<string, int> scores)
        {
            if (scores == null)
            {
                var all = (string[])_original.Clone();
                Array.Sort(all, StringComparer.Ordinal);
                return all;
            }
            if (scores.Count > _catalog.Length) return null;
            string best = null;
            int score = 0;
            foreach (var entry in scores)
            {
                string id = entry.Key;
                int n = entry.Value;
                if (Array.IndexOf(_catalog, id) < 0 || n < 0 || n > 1000) return null;
                if (n > 0 && Array.IndexOf(_original, id) >= 0 &&
                    (n > score || n == score && string.CompareOrdinal(id, best) < 0))
                {
                    best = id;
                    score = n;
                }
            }
            return best == null ? null : new[] { best };
        }

        // Only compact, internally generated v1 prompts reach here. Preserve recent chronology,
        // all short-term habit counts and the original save schema. Reject unfamiliar layouts.
        string Project(string text)
        {
            int c = text.IndexOf(Choices, StringComparison.Ordinal);
            int h = text.IndexOf(Habits, StringComparison.Ordinal);
            if (c < 0 || h <= c) return "";
            c += Choices.Length;
            h += Habits.Length;
            int ce = text.IndexOf(']', c);
            int he = text.IndexOf("}]", h, StringComparison.Ordinal);
            if (ce < c || ce >= h || he < h) return "";
            var rows = text.Substring(h, he - h).Split(new[] { "},{" }, StringSplitOptions.None);
            if (rows.Length != _catalog.Length + 1 ||
                !rows[rows.Length - 1].StartsWith("\"id\":\"none\",", StringComparison.Ordinal)) return "";
            Array.Sort(rows, 0, rows.Length - 1, StringComparer.Ordinal);
            text = text.Substring(0, c) + "\"" + string.Join("\",\"", _offered) + "\"" +
                text.Substring(ce, h - ce) + string.Join("},{", rows) + text.Substring(he);
            int w = text.IndexOf(Weeks, StringComparison.Ordinal);
            if (w >= 0)
            {
                w += Weeks.Length;
                if (!text.EndsWith("}}", StringComparison.Ordinal) || w > text.Length - 2) return "";
                var fields = text.Substring(w, text.Length - w - 2).Split(',');
                if (fields.Length != _original.Length + 1 ||
                    !fields[0].StartsWith("\"none\":", StringComparison.Ordinal)) return "";
                var ordered = new string[_offered.Length + 1];
                ordered[0] = fields[0];
                for (int i = 0; i < _offered.Length; ++i)
                {
                    string id = _offered[i];
                    string field = fields[1 + Array.IndexOf(_original, id)];
                    if (!field.StartsWith("\"" + id + "\":", StringComparison.Ordinal)) return "";
                    ordered[i + 1] = field;
                }
                text = text.Substring(0, w) + string.Join(",", ordered) + "}}";
            }
            try { return LocalStoryWire.Permitted(StoryAdvisor.Instructions, text, _offered.Length) ? text : ""; }
            catch (FormatException) { return ""; }
        }

        void Cut(string status)
        {
            _worker?.Cancel();
            _worker = null;
            _turn = null;
            _answer = null;
            _actor.Interrupt();
            _player.Stop();
            Weight = 0;
            Gesture = "";
            Status = status;
        }

        public void Interrupt() => Cut("interrupted");

        public bool End(StoryAdvisor.Ticket turn)
        {
            if (turn == null || turn != _turn) return false;
            Interrupt();
            return true;
        }

        bool Refresh(long nowMs, Frame f) =>
            _actor.Update(nowMs, f.Scene, f.Plot, f.Beat, f.Tone, f.Speaking, false, !f.Speaking);

        /// <summary>Replaces this actor's previous line. A non-speaking frame starts a preview.</summary>
        public StoryAdvisor.Ticket Begin(StoryWorker worker, long nowMs, Frame frame,
            IReadOnlyDictionary<string, int> scores = null, int ttlMs = 3500, string observation = "")
        {
            Cut("guarded");
            if (frame.Speaker != _speaker || !frame.Allowed || frame.Revision < 0 ||
                !_player.IsReady || ttlMs < 1 || ttlMs > 15000 || !Refresh(nowMs, frame) ||
                observation != "" && !_actor.Observe(nowMs, observation)) return null;
            if (worker == null || !worker.Ready) { Status = "unavailable"; return null; }
            _wall.Restart();
            var ticket = _actor.Request(nowMs, ttlMs);
            if (ticket == null) return null;
            _original = ticket.Choices;
            _offered = Select(scores);
            if (_offered == null) { Cut("guarded"); return null; }
            string prompt = Project(_actor.Prompt(ticket, nowMs));
            long left = ttlMs - _wall.ElapsedMilliseconds;
            if (prompt == "" || left <= 0) { Cut(prompt == "" ? "invalid" : "late"); return null; }
            _job = worker.Submit(StoryAdvisor.Instructions, prompt, _offered.Length, (int)left);
            if (_job <= 0) { Cut("unavailable"); return null; }
            _worker = worker;
            _frame = frame;
            _speaking = frame.Speaking;
            _ttl = ttlMs;
            _deadlineMs = nowMs + ttlMs;
            Status = "waiting";
            return _turn = ticket;
        }

        bool Live(long nowMs, Frame frame)
        {
            if (!frame.Allowed || frame.Speaker != _speaker || frame.Revision != _frame.Revision ||
                frame.Scene != _frame.Scene || frame.Plot != _frame.Plot || frame.Beat != _frame.Beat ||
                frame.Tone != _frame.Tone || _speaking && !frame.Speaking || !Refresh(nowMs, frame))
            {
                Cut("interrupted");
                return false;
            }
            _speaking = frame.Speaking;
            if (Status == "playing" && (nowMs >= _deadlineMs || _wall.ElapsedMilliseconds >= _ttl ||
                nowMs >= _receiptUntil))
            {
                Cut("late");
                return false;
            }
            return true;
        }

        static string Wire(int i) => "{\"choice\":" + i.ToString(CultureInfo.InvariantCulture) + "}";

        bool Receive(long nowMs, bool witnessedStill)
        {
            if (!_actor.Pending(_turn, nowMs) || _wall.ElapsedMilliseconds >= _ttl)
            {
                Cut("late");
                return false;
            }
            if (_worker != null)
            {
                StoryWorker.Reply reply = _worker.Poll();
                if (reply == null) return false;
                _worker = null; // Release immediately. Another actor can own the worker during preview.
                if (reply.Job != _job || reply.Error != "")
                {
                    Cut(reply.Error == "timeout" ? "late" : "invalid");
                    return false;
                }
                if (reply.Wire == Wire(0)) _answer = reply.Wire;
                for (int i = 0; i < _offered.Length; ++i)
                    if (reply.Wire == Wire(i + 1)) _answer = Wire(1 + Array.IndexOf(_original, _offered[i]));
                if (_answer == null) { Cut("invalid"); return false; }
                Status = "prepared";
            }
            if (!_speaking) return false;
            if (_wall.ElapsedMilliseconds >= _ttl) { Cut("late"); return false; }
            Gesture = _actor.Resolve(_turn, nowMs, _answer, true, witnessedStill);
            if (Gesture != "") return true;
            Cut(_answer == Wire(0) ? "still" : "invalid");
            return false;
        }

        /// <summary>Replace this actor's additive weight each frame. Never wait for the story worker.</summary>
        public float Tick(StoryAdvisor.Ticket turn, long nowMs, Frame frame, float emphasis, float pace,
            float fatigue, float familiarity, float energy, int repeats = 1, bool witnessedStill = false)
        {
            if (turn == null || turn != _turn || !Live(nowMs, frame)) return 0;
            if (Gesture == "")
            {
                if (!Receive(nowMs, witnessedStill)) return 0;
                if (_player.LastSequence == int.MaxValue ||
                    !_player.TryStart(1, _player.LastSequence + 1, nowMs, emphasis, pace, fatigue,
                        familiarity, energy, repeats))
                {
                    _actor.Report(turn, nowMs, false);
                    Cut("invalid");
                    return 0;
                }
                _receiptUntil = nowMs + StoryAdvisor.ReportWindowMs;
                Status = "playing";
            }
            _sampleAt = nowMs;
            Weight = _player.Sample(1, nowMs);
            if (!_player.Active) Cut(Status == "visible" ? "finished" : "unseen");
            return Weight;
        }

        /// <summary>Call once from the actual visible contribution callback, after sampling this frame.</summary>
        public bool ConfirmVisible(StoryAdvisor.Ticket turn, long nowMs, Frame frame)
        {
            if (turn == null || turn != _turn || Status != "playing" || _sampleAt != nowMs ||
                !Live(nowMs, frame) || Weight <= 0) return false;
            if (!_actor.Report(turn, nowMs, true)) { Cut("unseen"); return false; }
            Status = "visible";
            return true;
        }

        public string ExportMemory() => _actor.ExportMemory();
        public string ExportTrends() => _actor.ExportTrends();

        /// <summary>Advance retention before saving an idle character. Does not interrupt a line.</summary>
        public bool AdvanceIdle(long nowMs) => _turn == null &&
            _actor.Update(nowMs, "idle", "idle", "idle", "idle", false);

        public bool ImportMemory(string memory, string trends, long nowMs)
        {
            Cut("idle");
            _player = new GesturePlayer(1, _model, _seed);
            return _actor.ImportMemory(memory, trends, nowMs);
        }

        public bool ClearMemory(long nowMs)
        {
            Cut("idle");
            _player = new GesturePlayer(1, _model, _seed);
            return _actor.ClearMemory(nowMs);
        }
    }
}
