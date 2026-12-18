using System;
using System.Globalization;
using System.Text;

namespace LSM.GameAI
{
    /// <summary>Optional host-thread wrapper. The underlying StoryAdvisor owns every permission.</summary>
    public sealed class GestureRecollection
    {
        const int Weeks = 8, WeekMs = 604800000, SaveLimit = 4096;
        const long MaxClock = 9007199254740991L;
        readonly StoryAdvisor _story;
        readonly string _header;
        readonly string[] _catalog, _moments;
        readonly int _width, _stride;
        byte[] _counts;
        long _clock;
        int _phase, _slot = -1;
        bool _blocked, _speaking;
        StoryAdvisor.Ticket _ticket;
        string _selected, _beat, _tone;

        /// <param name="moments">Up to eight distinct beat/tone pairs. An empty array disables retention.</param>
        public GestureRecollection(string world, string save, string actor, string[] catalog,
            string[] moments, bool allowRepeat = false, string[] traits = null)
        {
            _story = new StoryAdvisor(world, save, actor, catalog, allowRepeat, traits);
            if (moments == null || moments.Length > 8) throw new ArgumentException(nameof(moments));
            for (int i = 0; i < moments.Length; ++i)
            {
                string key = moments[i];
                if (key == null || key.Length > 65 || Array.IndexOf(moments, key) != i)
                    throw new ArgumentException(nameof(moments));
                string[] pair = key.Split('/');
                if (pair.Length != 2 || !Marker(pair[0]) || !Marker(pair[1]))
                    throw new ArgumentException(nameof(moments));
            }
            _moments = (string[])moments.Clone();
            _catalog = (string[])catalog.Clone();
            _width = catalog.Length + 1;
            _stride = moments.Length * _width;
            _counts = new byte[Weeks * _stride];
            _header = "GCR1|" + world + "|" + save + "|" + actor + "|" +
                string.Join(",", catalog) + "|" + string.Join(",", moments);
        }

        static bool Marker(string s)
        {
            foreach (char c in s)
                if (!(c >= 'a' && c <= 'z' || c >= 'A' && c <= 'Z' || c >= '0' && c <= '9' ||
                      c == '_' || c == '-' || c == '.')) return false;
            return s.Length >= 1 && s.Length <= 32;
        }

        public void Interrupt()
        {
            _ticket = null;
            _selected = null;
            _beat = _tone = null;
            _speaking = false;
            _slot = -1;
            _story.Interrupt();
        }

        // Most frames only advance the phase. Even a jump of years costs one bounded shift.
        bool Advance(long nowMs)
        {
            if (_blocked || nowMs < _clock || nowMs > MaxClock)
            {
                Interrupt();
                _blocked = true;
                return false;
            }
            long elapsed = nowMs - _clock + _phase;
            _clock = nowMs;
            _phase = (int)(elapsed % WeekMs);
            if (elapsed >= WeekMs && _stride != 0)
            {
                int shift = (int)Math.Min(Weeks, elapsed / WeekMs) * _stride;
                Array.Copy(_counts, 0, _counts, shift, _counts.Length - shift);
                Array.Clear(_counts, 0, shift);
            }
            return true;
        }

        public bool Update(long nowMs, string scene, string plot, string beat, string tone,
            bool speaking = true, bool paused = false, bool preparing = false)
        {
            bool ok = Advance(nowMs) && _story.Update(nowMs, scene, plot, beat, tone, speaking, paused, preparing);
            if (!ok || paused) Interrupt();
            else
            {
                _speaking = speaking;
                if (_stride != 0 && (_beat != beat || _tone != tone))
                {
                    _beat = beat;
                    _tone = tone;
                    _slot = Array.IndexOf(_moments, beat + "/" + tone);
                }
            }
            return ok;
        }

        public bool Observe(long nowMs, string marker) => Advance(nowMs) && _story.Observe(nowMs, marker);

        public StoryAdvisor.Ticket Request(long nowMs, int ttlMs = 3500)
        {
            if (!Advance(nowMs)) return null;
            var ticket = _story.Request(nowMs, ttlMs);
            if (ticket != null)
            {
                _ticket = ticket;
                _selected = null;
            }
            return ticket;
        }

        public bool Pending(StoryAdvisor.Ticket ticket, long nowMs) =>
            ticket != null && ticket == _ticket && Advance(nowMs) && _story.Pending(ticket, nowMs);

        // Compute weights only for this beat, tone and the advisor's current eligible choices.
        public string Prompt(StoryAdvisor.Ticket ticket, long nowMs)
        {
            if (!Pending(ticket, nowMs)) return "";
            string prompt = ticket.Prompt;
            if (_slot < 0) return prompt;
            var field = new StringBuilder(",\"weeks_same_beat_tone_weight\":{");
            string[] choices = ticket.Choices;
            int total = 0;
            for (int i = 0; i <= choices.Length; ++i)
            {
                string id = i == 0 ? "none" : choices[i - 1];
                int column = i == 0 ? 0 : 1 + Array.IndexOf(_catalog, id);
                int index = _slot * _width + column;
                int weight = 0;
                for (int age = 0; age < Weeks; ++age)
                    weight += _counts[age * _stride + index] * (Weeks - age);
                if (i > 0) field.Append(',');
                field.Append('"').Append(id).Append("\":").Append(Number(weight));
                total += weight;
            }
            field.Append('}');
            if (total == 0 || prompt.Length + field.Length > 4096) return prompt;
            return prompt.Insert(prompt.Length - 1, field.ToString());
        }

        void Record(int column)
        {
            if (_slot < 0) return;
            int index = _slot * _width + column;
            if (_counts[index] < byte.MaxValue) ++_counts[index];
        }

        /// <summary>Explicit stillness receipt on the speaking frame, only for the worker's canonical zero.</summary>
        public string Resolve(StoryAdvisor.Ticket ticket, long nowMs, string wire, bool hostAllows,
            bool witnessedStill = false)
        {
            if (!Pending(ticket, nowMs)) return "";
            _selected = _story.Resolve(ticket, nowMs, wire, hostAllows);
            if (witnessedStill && hostAllows && _speaking && wire == "{\"choice\":0}") Record(0);
            return _selected;
        }

        public bool Report(StoryAdvisor.Ticket ticket, long nowMs, bool played)
        {
            if (ticket == null || ticket != _ticket || string.IsNullOrEmpty(_selected) ||
                !Advance(nowMs) || !_story.Report(ticket, nowMs, played)) return false;
            if (played) Record(1 + Array.IndexOf(_catalog, _selected));
            _selected = null;
            return true;
        }

        public string ExportMemory() => _story.ExportMemory();
        public string MemorySummary() => _story.MemorySummary();

        static string Number(int i) => i.ToString(CultureInfo.InvariantCulture);

        public string ExportTrends()
        {
            if (_stride == 0) return "";
            var text = new StringBuilder(_header).Append('\n').Append(Number(_phase));
            for (int i = 0; i < _counts.Length; i += _width)
            {
                bool any = false;
                for (int j = 0; j < _width; ++j) any |= _counts[i + j] != 0;
                if (!any) continue;
                text.Append('\n').Append(Number(i / _width));
                for (int j = 0; j < _width; ++j) text.Append('|').Append(Number(_counts[i + j]));
            }
            return text.ToString();
        }

        static bool Read(string text, int max, out int value) =>
            int.TryParse(text, NumberStyles.None, CultureInfo.InvariantCulture, out value) &&
            value >= 0 && value <= max && Number(value) == text;

        bool Restore(string text, byte[] restored, out int phase)
        {
            phase = 0;
            if (_stride == 0) return text == "";
            if (text == null || text.Length > SaveLimit) return false;
            string[] lines = text.Split('\n');
            int rows = Weeks * _moments.Length;
            if (lines.Length < 2 || lines.Length > rows + 2 || lines[0] != _header ||
                !Read(lines[1], WeekMs - 1, out phase)) return false;
            int last = -1;
            for (int i = 2; i < lines.Length; ++i)
            {
                string[] row = lines[i].Split('|');
                if (row.Length != _width + 1 || !Read(row[0], rows - 1, out int key) || key <= last)
                    return false;
                last = key;
                bool any = false;
                for (int j = 0; j < _width; ++j)
                {
                    if (!Read(row[j + 1], byte.MaxValue, out int count)) return false;
                    any |= count != 0;
                    restored[key * _width + j] = (byte)count;
                }
                if (!any) return false;
            }
            return true;
        }

        public bool ClearMemory(long nowMs) =>
            Load(null, _stride == 0 ? "" : _header + "\n0", nowMs, true);

        public bool ImportMemory(string memory, string trends, long nowMs) =>
            Load(memory, trends, nowMs, false);

        bool Load(string memory, string trends, long nowMs, bool clear)
        {
            Interrupt();
            _blocked = true;
            var restored = new byte[_counts.Length];
            if (!Restore(trends, restored, out int phase) ||
                !(clear ? _story.ClearMemory(nowMs) : _story.ImportMemory(memory, nowMs))) return false;
            _counts = restored;
            _phase = phase;
            _clock = nowMs;
            _blocked = false;
            return true;
        }
    }
}
