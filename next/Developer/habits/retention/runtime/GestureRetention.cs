using System;
using System.Collections.Generic;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;

namespace LSM.GameAI
{
    /// <summary>Optional game-thread owner of a scorer, direction and confirmed receipt history.</summary>
    public sealed class GestureRetention
    {
        const int Capacity = 64, Weeks = 8;
        const long MaxClock = 9007199254740991L, Week = 604800000L, Horizon = Weeks * Week;
        readonly GestureDirection _direction;
        readonly GestureHabits _habits;
        readonly string[] _catalog, _traits, _moments;
        readonly List<string> _ids = new List<string>();
        readonly List<long> _times = new List<long>();
        StoryAdvisor.Ticket _turn;
        long _clock;
        bool _quiet;

        public bool Ready { get; private set; }
        public string Status => !Ready ? "blocked" :
            _quiet && _direction.Status == "unavailable" ? "no_candidate" : _direction.Status;
        public string Gesture => Ready ? _direction.Gesture : "";
        public float Weight => Ready ? _direction.Weight : 0;
        public string[] Played => Ready ? _ids.ToArray() : Array.Empty<string>();

        public GestureRetention(string world, string save, string actor, string[] catalog,
            string[] moments, string profile, bool allowRepeat = false, string[] traits = null)
        {
            _habits = new GestureHabits(profile, catalog);
            if (!_habits.Ready) return;
            try { _direction = new GestureDirection(world, save, actor, catalog, moments, allowRepeat, traits); }
            catch (ArgumentException) { return; }
            _catalog = (string[])catalog.Clone();
            _traits = traits == null ? Array.Empty<string>() : (string[])traits.Clone();
            _moments = (string[])moments.Clone();
            Ready = true;
        }

        public void Interrupt()
        {
            _turn = null;
            _direction?.Interrupt();
        }

        public bool End(StoryAdvisor.Ticket turn)
        {
            if (turn == null || turn != _turn) return false;
            _turn = null;
            return _direction.End(turn);
        }

        void Block()
        {
            Interrupt();
            Ready = false;
            _ids.Clear();
            _times.Clear();
        }

        void DropFirst()
        {
            _ids.RemoveAt(0);
            _times.RemoveAt(0);
        }

        bool Advance(long nowMs, bool saving = false)
        {
            if (!Ready) return false;
            if (nowMs < _clock || nowMs > MaxClock) { Block(); return false; }
            if (saving && (_turn == null ? !_direction.AdvanceIdle(nowMs) : nowMs != _clock)) return false;
            _clock = nowMs;
            while (_times.Count > 0 && nowMs - _times[0] >= Horizon) DropFirst();
            return true;
        }

        void Record(string id, long at)
        {
            if (_ids.Count == Capacity) DropFirst();
            _ids.Add(id);
            _times.Add(at);
        }

        public StoryAdvisor.Ticket Begin(StoryWorker worker, long nowMs, GestureDirection.Frame frame,
            string role = "", string[] words = null, int ttlMs = 3500, string observation = "")
        {
            if (!Advance(nowMs)) return null;
            var scores = _habits.Scores(frame.Plot, frame.Beat, frame.Tone, _traits, Played, role, words);
            // Still revoke the prior turn, refresh the frame and record observations.
            // No move to review means no advisor ticket and no request cooldown.
            _quiet = scores.Count == 0;
            return _turn = _direction.Begin(_quiet ? null : worker, nowMs, frame, scores, ttlMs, observation);
        }

        void CheckTurn()
        {
            if (Status != "waiting" && Status != "prepared" && Status != "playing" && Status != "visible")
                _turn = null;
        }

        public float Tick(StoryAdvisor.Ticket turn, long nowMs, GestureDirection.Frame frame,
            float emphasis, float pace, float fatigue, float familiarity, float energy,
            int repeats = 1, bool witnessedStill = false)
        {
            if (turn == null || turn != _turn || !Advance(nowMs)) return 0;
            float weight = _direction.Tick(turn, nowMs, frame, emphasis, pace, fatigue, familiarity,
                energy, repeats, witnessedStill);
            if (witnessedStill && Status == "still") Record("none", nowMs);
            CheckTurn();
            return weight;
        }

        public bool ConfirmVisible(StoryAdvisor.Ticket turn, long nowMs, GestureDirection.Frame frame)
        {
            if (turn == null || turn != _turn || nowMs != _clock) return false;
            bool ok = _direction.ConfirmVisible(turn, nowMs, frame);
            if (ok) Record(Gesture, nowMs);
            CheckTurn();
            return ok;
        }

        static string Number(long n) => n.ToString(CultureInfo.InvariantCulture);
        string Header(long checkpoint) => "GCHS1|" + Number(checkpoint) + "|" + string.Join(",", _catalog);

        static string Digest(string body)
        {
            using (var sha = SHA256.Create())
                return BitConverter.ToString(sha.ComputeHash(Encoding.ASCII.GetBytes(body)))
                    .Replace("-", "").ToLowerInvariant();
        }

        /// <summary>Persist this text atomically with the game's independent checkpoint number.
        /// During a line, save at the latest tick. An empty result must not replace a save.</summary>
        public string Capture(long nowMs, long checkpoint)
        {
            if (checkpoint < 0 || checkpoint > MaxClock || !Advance(nowMs, true)) return "";
            var receipts = new string[_ids.Count];
            for (int i = 0; i < receipts.Length; ++i)
                receipts[i] = Number(nowMs - _times[i]) + ":" + _ids[i];
            string body = Header(checkpoint) + "~" + _direction.ExportMemory() + "~" +
                _direction.ExportTrends() + "~" + string.Join(",", receipts);
            return body + "~" + Digest(body);
        }

        int Column(string id) => id == "none" ? 0 : 1 + Array.IndexOf(_catalog, id);

        // ImportMemory has already checked both formats. Only a witnessed subset of zeros
        // belongs in the receipt log. Each matched decision still has its exact beat and tone.
        bool MatchesHistory(string memory, string trends)
        {
            int width = _catalog.Length + 1, stride = _moments.Length * width;
            int[] counts = new int[Weeks * stride];
            long phase = 0;
            if (stride != 0)
            {
                string[] weeks = trends.Split('\n');
                phase = int.Parse(weeks[1], CultureInfo.InvariantCulture);
                for (int i = 2; i < weeks.Length; ++i)
                {
                    var fields = weeks[i].Split('|');
                    int offset = int.Parse(fields[0], CultureInfo.InvariantCulture) * width;
                    for (int j = 0; j < width; ++j)
                        counts[offset + j] = int.Parse(fields[j + 1], CultureInfo.InvariantCulture);
                }
            }

            string[] rows = memory.Split('\n');
            int r = _ids.Count - 1, decisions = 0;
            long last = -StoryAdvisor.DecisionGapMs;
            for (int i = rows.Length - 1; i > 0; --i)
            {
                var row = rows[i].Split('|');
                if (row[0] == "observed") continue;
                long age = long.Parse(row[1], CultureInfo.InvariantCulture);
                if (age - last < StoryAdvisor.DecisionGapMs) return false;
                last = age;
                ++decisions;
                if (r >= 0 && _clock - _times[r] <= age)
                {
                    if (_clock - _times[r] != age || _ids[r] != row[6]) return false;
                    int slot = Array.IndexOf(_moments, row[4] + "/" + row[5]);
                    if (slot >= 0)
                    {
                        int offset = (age <= phase ? 0 : stride) + slot * width;
                        if (--counts[offset + Column(_ids[r])] < 0) return false;
                    }
                    --r;
                }
                else if (row[0] == "played") return false;
            }
            if (r >= 0)
            {
                long age = _clock - _times[r];
                if (age - last < StoryAdvisor.DecisionGapMs || decisions < 16 && age < Week) return false;
            }
            if (stride == 0) return true;

            // Older receipts no longer identify the moment. A receipt can account for at
            // most one count of the same ID and week, or none for an untracked moment.
            for (; r >= 0; --r)
            {
                int week = (int)((_clock - _times[r] + Week - 1 - phase) / Week);
                if (week >= Weeks) break;
                for (int i = week * stride + Column(_ids[r]); i < (week + 1) * stride; i += width)
                    if (counts[i] > 0) { --counts[i]; break; }
            }

            // Only a full ring can have evicted receipts still covered by GCR1. Fit the
            // minimum missing decisions into each bucket, respecting the gap at both edges.
            long earliest = _ids.Count == Capacity ? _clock - _times[0] + StoryAdvisor.DecisionGapMs : Horizon;
            for (int week = 0; week < Weeks; ++week)
            {
                int missing = 0;
                for (int i = week * stride; i < (week + 1) * stride; ++i) missing += counts[i];
                if (missing == 0) continue;
                long end = phase + week * Week;
                long oldest = Math.Max(earliest, end - Week + 1) + (missing - 1L) * StoryAdvisor.DecisionGapMs;
                if (oldest > end) return false;
                earliest = oldest + StoryAdvisor.DecisionGapMs;
            }
            return true;
        }

        /// <summary>Reject torn or mismatched saves. Failure interrupts and blocks until retry or Clear.</summary>
        public bool Restore(string snapshot, long nowMs, long checkpoint)
        {
            Block();
            if (_direction == null || nowMs < 0 || nowMs > MaxClock || checkpoint < 0 ||
                checkpoint > MaxClock || snapshot == null || snapshot.Length > 16384) return false;
            foreach (char c in snapshot) if (c != '\n' && (c < 32 || c > 126)) return false;
            string[] p = snapshot.Split(new[] { '~' }, 6);
            if (p.Length != 5 || p[0] != Header(checkpoint) || p[1].Length > 8192 ||
                p[2].Length > 4096 || p[3].Length > Capacity * 44 - 1 || p[4].Length != 64 ||
                Digest(snapshot.Substring(0, snapshot.Length - 65)) != p[4]) return false;
            long previous = Horizon + StoryAdvisor.DecisionGapMs - 1;
            if (p[3] != "")
            {
                string[] rows = p[3].Split(',');
                if (rows.Length > Capacity) return false;
                foreach (string entry in rows)
                {
                    var pair = entry.Split(':');
                    if (pair.Length != 2 || pair[0].Length > 10 ||
                        !long.TryParse(pair[0], NumberStyles.None, CultureInfo.InvariantCulture, out long age) ||
                        Number(age) != pair[0] || previous - age < StoryAdvisor.DecisionGapMs ||
                        pair[1] != "none" && Array.IndexOf(_catalog, pair[1]) < 0) return false;
                    Record(pair[1], nowMs - age);
                    previous = age;
                }
            }
            _clock = nowMs;
            Ready = _direction.ImportMemory(p[1], p[2], nowMs) && MatchesHistory(p[1], p[2]);
            return Ready;
        }

        public bool Clear(long nowMs)
        {
            Block();
            if (_direction == null || !_direction.ClearMemory(nowMs)) return false;
            _clock = nowMs;
            return Ready = true;
        }
    }
}
