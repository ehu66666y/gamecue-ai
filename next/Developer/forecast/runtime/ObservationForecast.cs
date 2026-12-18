using System;

namespace LSM.GameAI.Cooperation
{
    /// One host-owned observer and one outstanding sample. No inference or game actions.
    public sealed class ObservationForecast
    {
        // Bit positions correspond to ClueJournal directions 1..4, not their numeric masks.
        public const int NorthMask = 1, EastMask = 2, SouthMask = 4, WestMask = 8;

        public sealed class Ticket
        {
            public int Source { get; }
            public int Due { get; }
            public int Expires { get; }
            public int Visible { get; }

            internal Ticket(int tick, int step, int ttl, int visible)
            {
                Source = tick;
                Due = tick + step;
                Expires = Due + ttl;
                Visible = visible;
            }
        }

        public sealed class Hint
        {
            public string Response { get; }
            public string Reason { get; }
            public int Direction { get; }
            public int Deviation { get; }
            public int ObservedAt { get; }
            public int Expires { get; }

            internal Hint(Ticket sample, string response, string reason, int direction, int deviation)
            {
                Response = response;
                Reason = reason;
                Direction = direction;
                Deviation = deviation;
                ObservedAt = sample.Due;
                Expires = sample.Expires;
            }
        }

        readonly int user, actor, space, width, step, ttl, threshold, margin;
        readonly float[] expected;
        readonly double[] norms = new double[4];
        int clock = -1, lastStart = -1, observedMask;
        Ticket active;
        bool predicted;
        Hint result;

        public bool Ready { get; private set; }

        /// Space is a host-assigned version of the shared prediction/observation space. Zero disables.
        public ObservationForecast(int user, int actor, int space, int width,
            int step = 1, int ttl = 2, int threshold = 250, int margin = 50)
        {
            this.user = user;
            this.actor = actor;
            this.space = space;
            this.width = width;
            this.step = step;
            this.ttl = ttl;
            this.threshold = threshold;
            this.margin = margin;
            Ready = user > 0 && actor >= 1 && actor <= 256 && space > 0 &&
                width >= 2 && width <= 4096 && step >= 1 && step <= 3600 && ttl >= 1 && ttl <= 3600 &&
                threshold >= 1 && threshold <= 2000 && margin >= 1 && margin <= 2000;
            expected = Ready ? new float[4 * width] : Array.Empty<float>();
        }

        bool Owner(int user, int actor) => Ready && user == this.user && actor == this.actor;
        bool Owns(Ticket ticket, int user, int actor) =>
            Owner(user, actor) && ticket != null && ReferenceEquals(ticket, active);

        bool Advance(int now)
        {
            if (now < 0 || now < clock) return false;
            clock = now;
            return true;
        }

        void ForgetPrediction()
        {
            if (predicted)
            {
                Array.Clear(expected, 0, expected.Length);
                Array.Clear(norms, 0, norms.Length);
            }
            predicted = false;
        }

        void Reset()
        {
            ForgetPrediction();
            active = null;
            result = null;
            observedMask = 0;
        }

        // A duplicate from the right source still advances time. A foreign job never does.
        bool Live(Ticket ticket, int user, int actor, int space, int now)
        {
            if (!Owns(ticket, user, actor) || space != this.space) return false;
            if (Advance(now) && now < ticket.Expires) return true;
            Reset();
            return false;
        }

        /// Call at source capture, BEFORE dispatch. Pass this same object back, never an ID.
        public Ticket Begin(int user, int actor, int now, int visible)
        {
            if (!Owner(user, actor)) return null;
            if (!Advance(now) || visible < 1 || visible > 15 || now > int.MaxValue - step - ttl)
            {
                Reset();
                return null;
            }
            if (now == lastStart)
            {
                if (active != null && visible != active.Visible) Reset();
                return null;
            }
            Reset();
            lastStart = now;
            return active = new Ticket(now, step, ttl, visible);
        }

        static int Count(int mask) =>
            (mask & 1) + ((mask >> 1) & 1) + ((mask >> 2) & 1) + ((mask >> 3) & 1);

        /// Submit the predicted target vectors in source mask order, strictly before the target tick.
        public bool Predict(Ticket ticket, int user, int actor, int space, int now, float[] vectors)
        {
            if (!Live(ticket, user, actor, space, now) || predicted || result != null)
                return false;
            if (now >= ticket.Due || vectors == null || vectors.Length != Count(ticket.Visible) * width)
            {
                Reset();
                return false;
            }

            predicted = true;
            int i = 0;
            for (int sector = 0; sector < 4; ++sector)
            {
                if ((ticket.Visible & (1 << sector)) == 0) continue;
                double norm = 0;
                for (int j = 0; j < width; ++j)
                {
                    double x = vectors[i++];
                    if (!(Math.Abs(x) <= 1e6)) { Reset(); return false; }
                    norm += x * x;
                    expected[sector * width + j] = (float)x;
                }
                if (norm < 1e-12) { Reset(); return false; }
                norms[sector] = norm;
            }
            return true;
        }

        /// Only the host's visible sectors at Due may appear here. Zero and an empty array mean loss.
        public Hint Observe(Ticket ticket, int user, int actor, int space, int sampled, int now,
            int visible, float[] vectors)
        {
            if (!Live(ticket, user, actor, space, now) || result != null) return null;
            if (!predicted || sampled != ticket.Due || now < sampled ||
                visible < 0 || visible > 15 || vectors == null ||
                vectors.Length != Count(visible) * width)
            {
                Reset();
                return null;
            }

            int best = -1, second = -1, direction = 0, i = 0;
            for (int sector = 0; sector < 4; ++sector)
            {
                int bit = 1 << sector;
                if ((visible & bit) == 0) continue;
                bool comparable = (ticket.Visible & bit) != 0;
                double norm = 0, dot = 0;
                for (int j = 0; j < width; ++j)
                {
                    double x = vectors[i++];
                    if (!(Math.Abs(x) <= 1e6)) { Reset(); return null; }
                    norm += x * x;
                    if (comparable) dot += expected[sector * width + j] * x;
                }
                if (norm < 1e-12) { Reset(); return null; }
                if (!comparable) continue;
                double cosine = Math.Max(-1, Math.Min(1, dot / Math.Sqrt(norms[sector] * norm)));
                int score = (int)Math.Floor(1000 * (1 - cosine) + 0.5);
                if (score > best)
                {
                    second = best;
                    best = score;
                    direction = sector + 1;
                }
                else if (score > second) second = score;
            }

            ForgetPrediction();
            observedMask = visible;
            if (best < 0)
                result = new Hint(ticket, "ask", visible == 0 ? "lost" : "unseen", 0, -1);
            else if (best >= threshold)
                result = second >= 0 && best - second < margin
                    ? new Hint(ticket, "ask", "ambiguous", 0, best)
                    : new Hint(ticket, "look", "changed", direction, best);
            else if ((visible & ticket.Visible) != ticket.Visible)
                result = new Hint(ticket, "ask", "partial", 0, best);
            else
                result = new Hint(ticket, "wait", "matched", 0, best);
            return result;
        }

        /// Check again before presenting a hint. A visibility change permanently invalidates it.
        public bool Current(Hint hint, int user, int actor, int now, int visible)
        {
            if (!Owner(user, actor) || hint == null || !ReferenceEquals(hint, result)) return false;
            if (Advance(now) && now < hint.Expires && visible == observedMask) return true;
            Reset();
            return false;
        }

        public bool Revoke(Ticket ticket, int user, int actor)
        {
            if (!Owns(ticket, user, actor)) return false;
            Reset();
            return true;
        }

        /// Terminal. On reload, user change or encoder change, construct a fresh instance.
        public void Close()
        {
            Reset();
            Ready = false;
        }
    }
}
