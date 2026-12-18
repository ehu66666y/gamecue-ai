using System;
using System.Collections.Generic;

namespace LSM.GameAI
{
    // The host stamps the actor, revision, sequence and local time. A model may suggest only an ID.
    [Serializable]
    public sealed class MicroMotionCue
    {
        public string actorId;
        public int revision;
        public int sequence;
        public string intentId;
        public long issuedMs;
    }

    // Authored in the game. validForMs limits delivery age, independent of playback duration.
    [Serializable]
    public sealed class MicroMotionIntent
    {
        public string id;
        public string channel;
        public float amount;
        public int attackMs;
        public int holdMs;
        public int releaseMs;
        public int validForMs;
        public int priority;
    }

    // Unitless animation weights. The receiving game owns all rig and blend constraints.
    [Serializable]
    public struct MicroMotionFrame
    {
        public float gaze;
        public float nod;
        public float blink;
        public float shift;
        public float breath;
    }

    /// <summary>Use one mixer per actor on the game thread, with a single monotonic clock.</summary>
    public sealed class MicroMotionMixer
    {
        internal const long MaxIssuedMs = (1L << 53) - 1; // Exact integers in a JSON double.
        private const int Gaze = 0, Nod = 1, Blink = 2, Shift = 3, Breath = 4, ChannelCount = 5;
        private readonly Dictionary<string, Preset> _library;
        private readonly Track[] _tracks = new Track[ChannelCount];
        private readonly int _supported;
        private long _lastNowMs;

        public string ActorId { get; }
        public int Revision { get; private set; }
        public int LastSequence { get; private set; }

        /// <summary>Copy the catalog. A null channel list enables all channels. An empty list enables none.</summary>
        public MicroMotionMixer(string actorId, int revision, MicroMotionIntent[] intents,
            string[] supportedChannels = null)
        {
            Rules.Identifier(actorId, 64, nameof(actorId));
            if (revision < 0) throw new ArgumentOutOfRangeException(nameof(revision));
            if (intents == null || intents.Length < 1 || intents.Length > 64)
                throw new ArgumentException("Expected 1 to 64 motion intents.", nameof(intents));

            ActorId = actorId;
            Revision = revision;
            if (supportedChannels == null)
                _supported = (1 << ChannelCount) - 1;
            else
            {
                foreach (string channel in supportedChannels)
                {
                    int bit = 1 << ChannelIndex(channel);
                    if ((_supported & bit) != 0) throw new ArgumentException("Duplicate supported channel.");
                    _supported |= bit;
                }
            }

            _library = new Dictionary<string, Preset>(intents.Length, StringComparer.Ordinal);
            foreach (var intent in intents)
            {
                if (intent == null) throw new ArgumentException("Missing motion intent.");
                Rules.Identifier(intent.id, 64, "intent.id");
                if (_library.ContainsKey(intent.id)) throw new ArgumentException("Duplicate motion intent ID.");
                _library.Add(intent.id, new Preset(intent));
            }
        }

        private static int ChannelIndex(string channel)
        {
            switch (channel)
            {
                case "gaze": return Gaze;
                case "nod": return Nod;
                case "blink": return Blink;
                case "shift": return Shift;
                case "breath": return Breath;
                default: throw new ArgumentException("Unknown motion channel.", nameof(channel));
            }
        }

        /// <summary>The catalog can be shared by adapters that enable different channel subsets.</summary>
        public bool HasIntent(string intentId) =>
            intentId != null && intentId.Length <= 64 && _library.ContainsKey(intentId);

        internal bool ObserveTime(long nowMs)
        {
            if (nowMs < _lastNowMs) return false;
            _lastNowMs = nowMs;
            return true;
        }

        /// <summary>Only accepted offers consume a sequence number. All channels share that sequence.</summary>
        public bool TryOffer(MicroMotionCue cue, long nowMs)
        {
            if (!ObserveTime(nowMs) || cue == null || cue.actorId != ActorId || cue.revision != Revision ||
                cue.sequence <= LastSequence || cue.issuedMs < 0 || cue.issuedMs > MaxIssuedMs ||
                cue.issuedMs > nowMs || cue.intentId == null || cue.intentId.Length > 64 ||
                !_library.TryGetValue(cue.intentId, out var next) ||
                (_supported & (1 << next.Channel)) == 0 || nowMs - cue.issuedMs >= next.ValidForMs)
                return false;

            ref var track = ref _tracks[next.Channel];
            float current = track.ValueAt(nowMs); // Also retires completed envelopes between samples.
            if (track.Motion != null && track.Motion.Priority > next.Priority) return false;
            track = new Track { Motion = next, StartedMs = nowMs, From = current };
            LastSequence = cue.sequence;
            return true;
        }

        /// <summary>Backward samples are neutral. They never move the playback clock back.</summary>
        public MicroMotionFrame Sample(long nowMs)
        {
            if (!ObserveTime(nowMs)) return default;
            return new MicroMotionFrame
            {
                gaze = _tracks[Gaze].ValueAt(nowMs),
                nod = _tracks[Nod].ValueAt(nowMs),
                blink = _tracks[Blink].ValueAt(nowMs),
                shift = _tracks[Shift].ValueAt(nowMs),
                breath = _tracks[Breath].ValueAt(nowMs)
            };
        }

        /// <summary>Invalidate pending suggestions and clear playback without rewinding time.</summary>
        public bool Reset(int newRevision)
        {
            if (newRevision <= Revision) return false;
            Array.Clear(_tracks, 0, _tracks.Length);
            Revision = newRevision;
            LastSequence = 0;
            return true;
        }

        private sealed class Preset
        {
            public readonly int Channel, AttackMs, HoldMs, ReleaseMs, ValidForMs, Priority;
            public readonly float Amount;

            public Preset(MicroMotionIntent source)
            {
                Channel = ChannelIndex(source.channel);
                Amount = source.amount;
                AttackMs = source.attackMs;
                HoldMs = source.holdMs;
                ReleaseMs = source.releaseMs;
                ValidForMs = source.validForMs;
                Priority = source.priority;
                if (!(Amount >= (Channel == Blink ? 0f : -1f) && Amount <= 1f))
                    throw new ArgumentException("Invalid amount for motion intent " + source.id);
                if (AttackMs < 1 || AttackMs > 2000 || HoldMs < 0 || HoldMs > 4000 ||
                    ReleaseMs < 1 || ReleaseMs > 2000 || ValidForMs < 1 || ValidForMs > 2000 ||
                    Priority < 0 || Priority > 10)
                    throw new ArgumentException("Invalid timing or priority for motion intent " + source.id);
            }
        }

        private struct Track
        {
            public Preset Motion;
            public long StartedMs;
            public float From;

            public float ValueAt(long nowMs)
            {
                if (Motion == null) return 0f;
                // Subtract before comparing so timestamps near the clock ceiling cannot overflow.
                long age = nowMs - StartedMs;
                if (age < Motion.AttackMs)
                    return (float)(From + ((double)Motion.Amount - From) * Smooth(age, Motion.AttackMs));
                age -= Motion.AttackMs;
                if (age < Motion.HoldMs) return Motion.Amount;
                age -= Motion.HoldMs;
                if (age < Motion.ReleaseMs)
                    return (float)(Motion.Amount * (1 - Smooth(age, Motion.ReleaseMs)));
                Motion = null;
                return 0f;
            }

            private static double Smooth(long elapsed, int duration)
            {
                double t = (double)elapsed / duration;
                return t * t * (3 - 2 * t);
            }
        }
    }
}
