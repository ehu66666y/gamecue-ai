using System;

namespace LSM.GameAI.Cooperation
{
    /// Host-local, synchronous one-tick probe. No file, camera or action access.
    public sealed class TideProbe
    {
        readonly int user, actor, space;
        readonly int[] weights = new int[16];
        readonly ObservationForecast gate;
        public bool Ready => gate != null && gate.Ready;

        public TideProbe(int user, int actor, byte[] fit)
        {
            this.user = user;
            this.actor = actor;
            if (fit == null || fit.Length != 42 || fit[0] != 'T' || fit[1] != 'I' ||
                fit[2] != 'D' || fit[3] != '1') return;
            uint hash = 2166136261;
            for (int i = 0; i < 38; ++i)
                hash = unchecked((hash ^ fit[i]) * 16777619u);
            for (int i = 0; i < 4; ++i)
                if (fit[38 + i] != ((hash >> (8 * i)) & 255)) return;
            for (int i = 0; i < 16; ++i)
            {
                int p = 6 + 2 * i;
                weights[i] = unchecked((short)(fit[p] | fit[p + 1] << 8));
                if (Math.Abs(weights[i]) > 8192) return;
            }
            if (!FullRank(0) || !FullRank(8)) return;
            space = (int)(hash & 0x7fffffff) | 1;
            int threshold = fit[4] | fit[5] << 8;
            gate = new ObservationForecast(user, actor, space, 2, 1, 2, threshold, 25);
        }

        bool FullRank(int offset)
        {
            long aa = 0, bb = 0, ab = 0;
            for (int i = offset; i < offset + 4; ++i)
            {
                int a = weights[i], b = weights[i + 4];
                aa += a * a;
                bb += b * b;
                ab += a * b;
            }
            return aa * bb - ab * ab >= (1L << 44);
        }

        // Exactly four readings per visible sector, packed N E S W.
        float[] Encode(int mask, int[] samples, int offset)
        {
            if (mask < 0 || mask > 15 || samples == null) return null;
            int count = 0;
            for (int m = mask; m > 0; m >>= 1) count += m & 1;
            if (samples.Length != count * 4) return null;
            var vectors = new float[count * 2];
            for (int i = 0; i < count; ++i)
            {
                int a = 0, b = 0;
                for (int j = 0; j < 4; ++j)
                {
                    int v = samples[4 * i + j];
                    if (v < -4096 || v > 4096) return null;
                    a += v * weights[offset + j];
                    b += v * weights[offset + 4 + j];
                }
                vectors[2 * i] = a >> 9;
                vectors[2 * i + 1] = b >> 9;
            }
            return vectors; // The gate rejects a zero vector on either side.
        }

        public ObservationForecast.Ticket Begin(int now, int mask, int[] source)
        {
            if (!Ready) return null;
            var ticket = gate.Begin(user, actor, now, mask);
            if (ticket == null || !gate.Predict(ticket, user, actor, space, now,
                Encode(mask, source, 0))) return null;
            return ticket;
        }

        public ObservationForecast.Hint Observe(ObservationForecast.Ticket ticket, int sampled,
            int now, int mask, int[] actual) => Ready
            ? gate.Observe(ticket, user, actor, space, sampled, now, mask, Encode(mask, actual, 8))
            : null;

        public bool Current(ObservationForecast.Hint hint, int now, int mask) =>
            Ready && gate.Current(hint, user, actor, now, mask);
        public bool Revoke(ObservationForecast.Ticket ticket) =>
            Ready && gate.Revoke(ticket, user, actor);
        public void Close() => gate?.Close();
    }
}
