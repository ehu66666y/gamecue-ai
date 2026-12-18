using System;
using System.Security.Cryptography;

namespace LSM.GameAI
{
    /// <summary>One optional additive pose channel on one actor. Use a single game-thread clock.</summary>
    public sealed class GesturePlayer
    {
        public const int ModelBytes = 141;
        private const int HiddenScale = 255 * 64, OutputScale = HiddenScale * 64;
        private static readonly int[] Default = Decode(Convert.FromBase64String(GestureWeights.Data));
        private readonly int[] _weights;
        private readonly int _seed;
        private readonly int[] _x = new int[6], _hidden = new int[8];
        private long _now, _start;
        private int _pulse, _count, _attack, _hold, _fall;
        private double _from, _peak, _bend;
        private bool _releasing;

        public bool IsReady => _weights != null;
        public bool Active { get; private set; }
        public int Revision { get; private set; }
        public int LastSequence { get; private set; }

        /// <summary>Null loads the included profile. Invalid custom bytes disable the channel.</summary>
        public GesturePlayer(int revision, byte[] model = null, int seed = 0)
        {
            Revision = revision;
            _seed = seed & 65535;
            if (revision >= 0) _weights = model == null ? Default : Decode(model);
        }

        private static int[] Decode(byte[] data)
        {
            if (data.Length != ModelBytes || data[0] != 'G' || data[1] != 'C' || data[2] != 'G' ||
                data[3] != '1' || data[4] != 6 || data[5] != 8 || data[6] != 5 || data[7] != 64)
                return null;
            using (var sha = SHA256.Create())
            {
                var hash = sha.ComputeHash(data, 0, ModelBytes - 32);
                for (int i = 0; i < 32; ++i)
                    if (hash[i] != data[ModelBytes - 32 + i]) return null;
            }
            var table = new int[101];
            for (int i = 0; i < table.Length; ++i)
            {
                int u = data[8 + i];
                if (u == 128) return null;
                table[i] = u > 127 ? u - 256 : u;
            }
            return table;
        }

        private static bool Unit(float value) => value >= 0f && value <= 1f;
        private static int Encode(float value) => 2 * (int)(value * 255.0 + 0.5) - 255;

        private int Readout(int row, int min, int span)
        {
            int offset = 56 + row * 9;
            int sum = _weights[offset + 8] * HiddenScale;
            for (int k = 0; k < 8; ++k) sum += _hidden[k] * _weights[offset + k];
            sum = Math.Min(OutputScale, Math.Max(0, sum));
            return min + (sum * span + OutputScale / 2) / OutputScale;
        }

        // Run once per pulse, including a reproducible accent independent of the frame rate.
        private void Predict()
        {
            long phase = (32768L + _seed * 27719L + (LastSequence - 1L) * 40503L + _pulse * 16001L) & 65535L;
            _x[5] = 2 * (int)((phase * 255 + 32767) / 65535) - 255;
            for (int j = 0; j < 8; ++j)
            {
                int offset = j * 7;
                int sum = _weights[offset + 6] * 255;
                for (int k = 0; k < 6; ++k) sum += _x[k] * _weights[offset + k];
                _hidden[j] = Math.Max(0, sum);
            }
            _peak = Readout(0, 50, 950) / 1000.0;
            _attack = Readout(1, 40, 320);
            _hold = Readout(2, 0, 480);
            _fall = Readout(3, 60, 500);
            _bend = Readout(4, 0, 1000) * 0.0016 - 0.8;
        }

        /// <summary>Host-approved start. A new sequence blends from the current pose.</summary>
        public bool TryStart(int revision, int sequence, long nowMs, float emphasis, float pace,
            float fatigue, float familiarity, float energy, int repeats = 1)
        {
            if (!IsReady || revision != Revision || sequence <= LastSequence || nowMs < _now ||
                repeats < 1 || repeats > 3 || !Unit(emphasis) || !Unit(pace) || !Unit(fatigue) ||
                !Unit(familiarity) || !Unit(energy)) return false;

            _from = ValueAt(nowMs);
            _now = _start = nowMs;
            LastSequence = sequence;
            _pulse = 0;
            _count = repeats;
            _x[0] = Encode(emphasis);
            _x[1] = Encode(pace);
            _x[2] = Encode(fatigue);
            _x[3] = Encode(familiarity);
            _x[4] = Encode(energy);
            Predict();
            _releasing = false;
            Active = true;
            return true;
        }

        private double Ease(double t)
        {
            double u = t + _bend * t * (1.0 - t);
            return u * u * (3.0 - 2.0 * u);
        }

        private double ValueAt(long nowMs)
        {
            while (Active)
            {
                long age = nowMs - _start;
                if (_releasing)
                {
                    if (age < _fall) return _from * Ease((_fall - age) / (double)_fall);
                    Stop();
                    break;
                }
                if (age < _attack) return _from + (_peak - _from) * Ease(age / (double)_attack);
                if (age < _attack + _hold) return _peak;
                int length = _attack + _hold + _fall;
                if (age < length) return _peak * Ease((length - age) / (double)_fall);
                if (++_pulse >= _count)
                {
                    Stop();
                    break;
                }
                _start += length; // age >= length, even near long.MaxValue.
                _from = 0.0;
                Predict();
            }
            return 0.0;
        }

        /// <summary>Replace the channel's previous weight every frame, including zero.</summary>
        public float Sample(int revision, long nowMs)
        {
            if (revision != Revision)
            {
                Stop();
                return 0f;
            }
            if (nowMs < _now) return 0f;
            _now = nowMs;
            return (float)ValueAt(nowMs);
        }

        /// <summary>Ease out and discard any remaining pulses. Repeated calls never extend a fade.</summary>
        public bool Release(int revision, long nowMs, int durationMs = 90)
        {
            if (!Active || revision != Revision || nowMs < _now || durationMs < 1 || durationMs > 560)
                return false;
            _now = nowMs;
            double value = ValueAt(nowMs);
            if (!Active) return false;
            if (_releasing) return true;
            if (value == 0.0)
            {
                Stop();
                return true;
            }
            _from = value;
            _start = nowMs;
            _fall = durationMs;
            _bend = 0.0;
            _releasing = true;
            return true;
        }

        /// <summary>Cancel immediately, retaining the clock and replay guard.</summary>
        public void Stop()
        {
            Active = false;
            _releasing = false;
        }

        /// <summary>Invalidate outstanding work. Continue using the same monotonic clock.</summary>
        public bool Reset(int newRevision)
        {
            if (!IsReady || newRevision <= Revision) return false;
            Stop();
            Revision = newRevision;
            LastSequence = 0;
            return true;
        }
    }
}
