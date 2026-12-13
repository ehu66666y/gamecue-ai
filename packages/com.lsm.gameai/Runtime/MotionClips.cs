using System;
using System.Collections.Generic;

namespace LSM.GameAI
{
    // Unity JsonUtility and hosts using public-field JSON can share this wire format.
    [Serializable]
    public sealed class MotionClipPack
    {
        public int version;
        public MotionClip[] clips;
    }

    [Serializable]
    public sealed class MotionClip
    {
        public string id;
        public int durationMs;
        public MotionClipChannel[] channels;
    }

    [Serializable]
    public sealed class MotionClipChannel
    {
        public string name;
        public MotionClipKey[] keys;
    }

    [Serializable]
    public sealed class MotionClipKey
    {
        public int ms;
        public float value;
    }

    /// <summary>A validated snapshot of recorded curves. The game owns playback time and rig bindings.</summary>
    public sealed class MotionClipLibrary
    {
        private readonly Dictionary<string, Dictionary<string, Key[]>> _clips =
            new Dictionary<string, Dictionary<string, Key[]>>(StringComparer.Ordinal);

        private readonly struct Key
        {
            public readonly int Ms;
            public readonly float Value;
            public Key(int ms, float value) { Ms = ms; Value = value; }
        }

        public MotionClipLibrary(MotionClipPack pack)
        {
            if (pack == null || pack.version != 1 || pack.clips == null ||
                pack.clips.Length < 1 || pack.clips.Length > 64)
                throw new ArgumentException("Expected a version 1 pack with 1 to 64 clips.");

            int remaining = 65536;
            foreach (var clip in pack.clips)
            {
                if (clip == null || clip.durationMs < 1 || clip.durationMs > 60000 ||
                    clip.channels == null || clip.channels.Length < 1 || clip.channels.Length > 64)
                    throw new ArgumentException("Invalid clip duration or channel count.");
                Rules.Identifier(clip.id, 64, "clip.id");
                if (_clips.ContainsKey(clip.id)) throw new ArgumentException("Duplicate clip ID.");
                var channels = new Dictionary<string, Key[]>(StringComparer.Ordinal);
                foreach (var channel in clip.channels)
                {
                    if (channel == null || channel.keys == null || channel.keys.Length < 2 ||
                        channel.keys.Length > 1024 || channel.keys.Length > remaining)
                        throw new ArgumentException("Invalid channel key count or pack exceeds 65536 keys.");
                    Rules.Identifier(channel.name, 64, "channel.name");
                    if (channels.ContainsKey(channel.name)) throw new ArgumentException("Duplicate channel name.");
                    var keys = new Key[channel.keys.Length];
                    remaining -= keys.Length;
                    for (int i = 0; i < keys.Length; i++)
                    {
                        var key = channel.keys[i];
                        if (key == null || !(key.value >= -1f && key.value <= 1f) ||
                            (i == 0 ? key.ms != 0 : key.ms <= keys[i - 1].Ms) ||
                            (i == keys.Length - 1 && key.ms != clip.durationMs))
                            throw new ArgumentException("Expected increasing keys from zero to duration with values in [-1, 1].");
                        keys[i] = new Key(key.ms, key.value);
                    }
                    channels.Add(channel.name, keys);
                }
                _clips.Add(clip.id, channels);
            }
        }

        /// <summary>Sample a named curve at fractional milliseconds, including both endpoints.</summary>
        public bool TrySample(string clipId, string channel, double elapsedMs, out float value)
        {
            value = 0f;
            if (string.IsNullOrEmpty(clipId) || clipId.Length > 64 ||
                string.IsNullOrEmpty(channel) || channel.Length > 64 ||
                !_clips.TryGetValue(clipId, out var channels) || !channels.TryGetValue(channel, out var keys) ||
                !(elapsedMs >= 0 && elapsedMs <= keys[keys.Length - 1].Ms)) return false;

            int lo = 0, hi = keys.Length - 1;
            while (hi - lo > 1)
            {
                int mid = (lo + hi) / 2;
                if (keys[mid].Ms <= elapsedMs) lo = mid;
                else hi = mid;
            }
            double t = (elapsedMs - keys[lo].Ms) / (keys[hi].Ms - keys[lo].Ms);
            value = (float)((1d - t) * keys[lo].Value + t * keys[hi].Value);
            return true;
        }
    }
}
