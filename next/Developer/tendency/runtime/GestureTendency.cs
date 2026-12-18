using System;
using System.Collections.Generic;

namespace LSM.GameAI
{
    /// <summary>Optional, beat-local gate before GestureDirection. Never starts a pose.</summary>
    public sealed class GestureTendency
    {
        public readonly string Reason, Candidate;
        public readonly int Score, TtlMs;

        GestureTendency(string reason, string candidate = "", int score = 0, int ttl = 0)
        {
            Reason = reason;
            Candidate = candidate;
            Score = score;
            TtlMs = ttl;
        }

        static bool Marker(string id)
        {
            if (string.IsNullOrEmpty(id) || id.Length > 32 || id == "still" || id == "none") return false;
            foreach (char c in id)
                if (!(c >= 'A' && c <= 'Z' || c >= 'a' && c <= 'z' || c >= '0' && c <= '9' ||
                      c == '-' || c == '_' || c == '.')) return false;
            return true;
        }

        // Index keys ordinally even if a caller uses a case-insensitive dictionary.
        static bool Read(string[] ids, IReadOnlyDictionary<string, int> map, int[] values)
        {
            if (map == null || map.Count > ids.Length) return false;
            foreach (var pair in map)
            {
                int i = Array.IndexOf(ids, pair.Key);
                if (i < 0 || pair.Value < 0 || pair.Value > 1000) return false;
                values[i] = pair.Value;
            }
            return true;
        }

        /// <summary>Oldest to newest confirmed receipts. Missing or zero host priority forbids a pose.</summary>
        public static GestureTendency Choose(string[] catalog, IReadOnlyDictionary<string, int> scores,
            IReadOnlyDictionary<string, int> priority, string[] played,
            int remainingMs, int reserveMs, int minimumMs)
        {
            if (catalog == null || catalog.Length < 1 || catalog.Length > 8 ||
                played == null || played.Length > 64 || remainingMs < 0 || reserveMs < 0 ||
                minimumMs < 1 || minimumMs > 15000) return new GestureTendency("invalid");
            int n = catalog.Length;
            var local = new int[n];
            var host = new int[n];
            var last = new int[n];
            for (int i = 0; i < n; i++)
                if (!Marker(catalog[i]) || Array.IndexOf(catalog, catalog[i]) != i)
                    return new GestureTendency("invalid");
            if (!Read(catalog, scores, local) || !Read(catalog, priority, host))
                return new GestureTendency("invalid");
            for (int j = 0; j < played.Length; j++)
            {
                if (played[j] == "none") continue;
                int i = Array.IndexOf(catalog, played[j]);
                if (i < 0) return new GestureTendency("invalid");
                last[i] = j + 1;
            }

            int best = -1;
            bool tied = false, proposed = false;
            for (int i = 0; i < n; i++)
            {
                if (local[i] <= 0) continue;
                proposed = true;
                if (host[i] <= 0) continue;
                int rank = best < 0 ? 1 : local[i] - local[best];
                if (rank == 0) rank = host[i] - host[best];
                if (rank == 0) rank = last[best] - last[i];
                if (rank > 0) { best = i; tied = false; }
                else if (rank == 0) tied = true;
            }
            if (best < 0) return new GestureTendency(proposed ? "blocked" : "no_candidate");
            if (tied) return new GestureTendency("tie");
            int ttl = Math.Min(15000, remainingMs - reserveMs);
            if (ttl < minimumMs) return new GestureTendency("budget");
            return new GestureTendency("review", catalog[best], local[best], ttl);
        }

        /// <summary>Call once immediately on this line. Even a skipped line retires earlier work.</summary>
        public StoryAdvisor.Ticket Begin(GestureDirection direction, StoryWorker worker, long nowMs,
            GestureDirection.Frame frame, string observation = "")
        {
            if (Reason != "review")
                return direction.Begin(null, nowMs, frame, new Dictionary<string, int>(), 1, observation);
            var score = new Dictionary<string, int>(StringComparer.Ordinal) { { Candidate, Score } };
            return direction.Begin(worker, nowMs, frame, score, TtlMs, observation);
        }
    }
}
