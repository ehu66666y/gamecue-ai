using System;

namespace LSM.GameAI
{
    [Serializable]
    public sealed class MotionBeat
    {
        public string intentId;
        public int delayMs;
    }

    [Serializable]
    public sealed class MotionReaction
    {
        public string eventId;
        public string[] require;
        public string[] exclude;
        public int cooldownMs;
        public MotionBeat[] beats;
        public string repeat = "replace";
    }

    /// <summary>Schedules authored IDs on the caller's clock. Tick and Trigger run on the same thread.</summary>
    public sealed class MotionTimeline
    {
        private const int Capacity = 32;
        private readonly string _actorId;
        private readonly MotionReaction[] _rules;
        private readonly long[] _readyAt;
        private readonly Pending[] _pending = new Pending[Capacity];
        private readonly Action<MicroMotionCue> _emit;
        private readonly MicroMotionMixer _mixer;
        private readonly MicroMotionCue _scratch;
        private int _count, _revision, _sequence;
        private long _lastNowMs;
        private bool _ticking;

        private struct Pending
        {
            public long DueMs;
            public string EventId;
            public string IntentId;
        }

        /// <summary>Dispatch independent snapshots to a game callback. Any valid game ID is allowed.</summary>
        public MotionTimeline(string actorId, int revision, MotionReaction[] rules, Action<MicroMotionCue> emit)
            : this(actorId, revision, rules, emit ?? throw new ArgumentNullException(nameof(emit)), null) { }

        internal MotionTimeline(MicroMotionMixer mixer, MotionReaction[] rules)
            : this(mixer.ActorId, mixer.Revision, rules, null, mixer) { }

        private MotionTimeline(string actorId, int revision, MotionReaction[] rules,
            Action<MicroMotionCue> emit, MicroMotionMixer mixer)
        {
            Rules.Identifier(actorId, 64, nameof(actorId));
            if (revision < 0) throw new ArgumentOutOfRangeException(nameof(revision));
            if (rules == null || rules.Length < 1 || rules.Length > 64)
                throw new ArgumentException("Expected 1 to 64 motion reactions.", nameof(rules));
            _actorId = actorId;
            _revision = revision;
            _emit = emit;
            _mixer = mixer;
            if (mixer != null) _scratch = new MicroMotionCue();
            _rules = new MotionReaction[rules.Length];
            _readyAt = new long[rules.Length];
            for (int i = 0; i < rules.Length; ++i) _rules[i] = CopyRule(rules[i]);
        }

        private MotionReaction CopyRule(MotionReaction source)
        {
            if (source == null) throw new ArgumentException("Missing motion reaction.");
            Rules.Identifier(source.eventId, 64, "reaction.eventId");
            string repeat = string.IsNullOrEmpty(source.repeat) ? "replace" : source.repeat;
            if (repeat != "replace" && repeat != "queue" && repeat != "ignore" && repeat != "replay")
                throw new ArgumentException("Unknown repeat mode for " + source.eventId);
            var require = source.require ?? Array.Empty<string>();
            var exclude = source.exclude ?? Array.Empty<string>();
            if (!ValidTags(require) || !ValidTags(exclude))
                throw new ArgumentException("Expected up to 16 distinct tags per list.");
            foreach (string tag in require)
                if (Array.IndexOf(exclude, tag) >= 0)
                    throw new ArgumentException("A tag cannot be both required and excluded.");
            if (source.cooldownMs < 0 || source.cooldownMs > 60000 ||
                source.beats == null || source.beats.Length < 1 || source.beats.Length > 8)
                throw new ArgumentException("Invalid cooldown or beat count for " + source.eventId);
            var beats = new MotionBeat[source.beats.Length];
            for (int i = 0; i < beats.Length; ++i)
            {
                var beat = source.beats[i] ?? throw new ArgumentException("Missing motion beat.");
                Rules.Identifier(beat.intentId, 64, "beat.intentId");
                if (_mixer != null && !_mixer.HasIntent(beat.intentId))
                    throw new ArgumentException("Unknown motion intent " + beat.intentId);
                if (beat.delayMs < 0 || beat.delayMs > 4000)
                    throw new ArgumentException("Beat delay must be in [0, 4000] ms.");
                beats[i] = new MotionBeat { intentId = beat.intentId, delayMs = beat.delayMs };
            }
            return new MotionReaction
            {
                eventId = source.eventId, repeat = repeat, cooldownMs = source.cooldownMs, beats = beats,
                require = (string[])require.Clone(), exclude = (string[])exclude.Clone()
            };
        }

        private static bool ValidTags(string[] tags)
        {
            if (tags.Length > 16) return false;
            for (int i = 0; i < tags.Length; ++i)
            {
                string tag = tags[i];
                if (string.IsNullOrEmpty(tag) || tag.Length > 64 || Array.IndexOf(tags, tag, 0, i) >= 0)
                    return false;
                foreach (char c in tag)
                    if (!(c >= 'A' && c <= 'Z') && !(c >= 'a' && c <= 'z') && !(c >= '0' && c <= '9') &&
                        c != '_' && c != '.' && c != '-') return false;
            }
            return true;
        }

        private static bool Matches(MotionReaction rule, string[] tags)
        {
            foreach (string tag in rule.require)
                if (Array.IndexOf(tags, tag) < 0) return false;
            foreach (string tag in rule.exclude)
                if (Array.IndexOf(tags, tag) >= 0) return false;
            return true;
        }

        private bool ObserveTime(long nowMs)
        {
            if (_mixer != null)
            {
                if (_revision != _mixer.Revision) Clear(_mixer.Revision);
                return _mixer.ObserveTime(nowMs);
            }
            if (nowMs < _lastNowMs) return false;
            _lastNowMs = nowMs;
            return true;
        }

        /// <summary>The first matching rule owns the event, including during its cooldown.</summary>
        public bool Trigger(string eventId, string[] tags, int revision, long nowMs)
        {
            tags = tags ?? Array.Empty<string>();
            if (!ObserveTime(nowMs) || revision != _revision || !ValidTags(tags)) return false;
            for (int i = 0; i < _rules.Length; ++i)
            {
                var rule = _rules[i];
                if (rule.eventId != eventId || !Matches(rule, tags)) continue;
                if (nowMs < _readyAt[i] || !Schedule(rule, nowMs)) return false;
                _readyAt[i] = nowMs + rule.cooldownMs;
                return true;
            }
            return false;
        }

        private bool Schedule(MotionReaction rule, long nowMs)
        {
            // Preflight the entire batch before changing the queue or consuming a cooldown.
            long start = nowMs;
            int keep = _count;
            for (int i = 0; i < _count; ++i)
            {
                if (_pending[i].EventId != rule.eventId) continue;
                if (rule.repeat == "ignore") return false;
                if (rule.repeat == "replace") --keep;
                if (rule.repeat == "queue") start = Math.Max(start, _pending[i].DueMs + 1);
            }
            if (keep + rule.beats.Length > Capacity) return false;
            foreach (var beat in rule.beats)
                if (start > MicroMotionMixer.MaxIssuedMs - beat.delayMs) return false;
            if (keep != _count)
            {
                int n = 0;
                for (int i = 0; i < _count; ++i)
                    if (_pending[i].EventId != rule.eventId) _pending[n++] = _pending[i];
                _count = n;
            }
            foreach (var beat in rule.beats)
            {
                long due = start + beat.delayMs;
                int i = _count++;
                // Keep equal deadlines in insertion order, including ties across events.
                while (i > 0 && _pending[i - 1].DueMs > due)
                {
                    _pending[i] = _pending[i - 1];
                    --i;
                }
                _pending[i] = new Pending { DueMs = due, EventId = rule.eventId, IntentId = beat.intentId };
            }
            return true;
        }

        /// <summary>Dispatch up to 32 due cues. Callback-triggered events never recurse into Tick.</summary>
        public int Tick(long nowMs)
        {
            if (_ticking || !ObserveTime(nowMs)) return 0;
            int revision = _revision;
            int sent = 0;
            _ticking = true;
            try
            {
                while (sent < Capacity && revision == _revision && _count > 0 && _pending[0].DueMs <= nowMs)
                {
                    var pending = _pending[0];
                    Array.Copy(_pending, 1, _pending, 0, --_count);
                    _pending[_count] = default;
                    int last = _mixer == null ? _sequence : _mixer.LastSequence;
                    if (last == int.MaxValue) continue;
                    var cue = _scratch ?? new MicroMotionCue();
                    cue.actorId = _actorId;
                    cue.revision = revision;
                    cue.sequence = last + 1;
                    cue.intentId = pending.IntentId;
                    cue.issuedMs = pending.DueMs;
                    if (_mixer != null)
                    {
                        if (_mixer.TryOffer(cue, nowMs)) ++sent;
                    }
                    else
                    {
                        _sequence = cue.sequence;
                        ++sent;
                        _emit(cue);
                    }
                }
            }
            finally { _ticking = false; }
            return sent;
        }

        public bool Reset(int newRevision)
        {
            if (_mixer != null && _revision != _mixer.Revision) Clear(_mixer.Revision);
            if (newRevision <= _revision || (_mixer != null && !_mixer.Reset(newRevision))) return false;
            Clear(newRevision);
            return true;
        }

        private void Clear(int revision)
        {
            Array.Clear(_pending, 0, _pending.Length);
            Array.Clear(_readyAt, 0, _readyAt.Length);
            _count = _sequence = 0;
            _revision = revision;
        }
    }

    /// <summary>Optional binding that turns due timeline cues into normalized animation weights.</summary>
    public sealed class MotionPersonality
    {
        private readonly MicroMotionMixer _mixer;
        private readonly MotionTimeline _timeline;

        public MotionPersonality(MicroMotionMixer mixer, MotionReaction[] rules)
        {
            _mixer = mixer ?? throw new ArgumentNullException(nameof(mixer));
            _timeline = new MotionTimeline(mixer, rules);
        }

        public bool Trigger(string eventId, string[] tags, int revision, long nowMs) =>
            _timeline.Trigger(eventId, tags, revision, nowMs);

        public MicroMotionFrame Sample(long nowMs)
        {
            _timeline.Tick(nowMs);
            return _mixer.Sample(nowMs);
        }

        public bool Reset(int revision) => _timeline.Reset(revision);
    }
}
