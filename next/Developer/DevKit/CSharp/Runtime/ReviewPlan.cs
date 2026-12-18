using System;
using System.Collections.Generic;
using System.Linq;

namespace LSM.GameAI
{
    /// <summary>
    /// A bounded vote from one local model family or independent game signal.
    /// Scores use fixed point [-10000, 10000], in the order of Request.Choices.
    /// A family name counts once, even across quantizations, retries and threads.
    /// </summary>
    public sealed class ReviewVote
    {
        public ReviewRequest Request { get; }
        public string Family { get; }
        public IReadOnlyList<int> Scores { get; }
        public int Floor { get; }
        public int Margin { get; }

        public ReviewVote(ReviewRequest request, string family, int[] scores, int floor, int margin)
        {
            Request = request;
            Family = family;
            Scores = scores != null && scores.Length <= 8 ? Array.AsReadOnly((int[])scores.Clone()) : null;
            Floor = floor;
            Margin = margin;
        }

        internal bool Valid(ReviewRequest request) =>
            Request == request && !string.IsNullOrEmpty(Family) && Family.Length <= 64 &&
            Family.All(c => (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_' || c == '-') &&
            Floor >= -10000 && Floor <= 10000 && Margin > 0 && Margin <= 20000 &&
            Scores != null && Scores.Count == request.Choices.Count && Scores.All(s => s >= -10000 && s <= 10000);

        /// <summary>Use an embedder's query vector and one vector per offered label. No text is sent here.</summary>
        public static ReviewVote Cosines(ReviewRequest request, string family, float[] query,
            float[][] labels, int floor, int margin)
        {
            if (request == null || labels == null || labels.Length != request.Choices.Count ||
                query == null || query.Length < 1 || query.Length > 16384) return null;
            var scores = new int[labels.Length];
            for (int i = 0; i < labels.Length; i++)
            {
                var row = labels[i];
                if (row == null || row.Length != query.Length) return null;
                double qa = 0, qb = 0, dot = 0;
                for (int j = 0; j < row.Length; j++)
                {
                    double a = query[j], b = row[j];
                    qa += a * a;
                    qb += b * b;
                    dot += a * b;
                }
                double value = dot / Math.Sqrt(qa * qb);
                if (!(value >= -1.000001 && value <= 1.000001)) return null;
                scores[i] = (int)Math.Round(value * 10000, MidpointRounding.AwayFromZero);
            }
            var result = new ReviewVote(request, family, scores, floor, margin);
            return result.Valid(request) ? result : null;
        }
    }

    /// <summary>
    /// Per-turn advisory plan. Different score scales never get averaged.
    /// Only unanimous, individually decisive votes can bypass the optional reviewer.
    /// A model result is always a proposal for display, never consent.
    /// </summary>
    public sealed class ReviewPlan
    {
        internal ReviewRequest Original { get; }
        public ReviewRequest Request { get; }
        public string Next { get; }
        public string Reason { get; }
        public string ChoiceId { get; }
        public int Decisive { get; }
        public int Families { get; }
        public bool Disagreement { get; }

        ReviewPlan(ReviewRequest original, ReviewRequest ranked, string next, string reason, string choiceId,
            int decisive, int families, bool disagreement)
        {
            Original = original;
            Request = ranked;
            Next = next;
            Reason = reason;
            ChoiceId = choiceId;
            Decisive = decisive;
            Families = families;
            Disagreement = disagreement;
        }

        /// <summary>
        /// Return null on a stale, incomplete or invalid panel. Each threshold must be
        /// calibrated independently on development data. One family can request a review.
        /// Set quorum to one explicitly to trust one locally validated family on its own.
        /// </summary>
        public static ReviewPlan Combine(ReviewRequest request, ReviewVote[] votes, int quorum = 2)
        {
            if (request == null || ReviewProtocol.Encode(request) == null || votes == null ||
                votes.Length < 1 || votes.Length > 16 || quorum < 1 || quorum > 16) return null;
            int n = request.Choices.Count;
            var families = new HashSet<string>(StringComparer.Ordinal);
            var wins = new int[n];
            int decisive = 0, preferred = -1;
            bool conflict = false;
            foreach (var vote in votes)
            {
                if (vote == null || !vote.Valid(request) || !families.Add(vote.Family)) return null;
                int winner = -1, best = int.MinValue, next = int.MinValue;
                for (int i = 0; i < n; i++)
                {
                    int score = vote.Scores[i];
                    if (score > best) { next = best; best = score; winner = i; }
                    else if (score > next) next = score;
                    for (int j = 0; j < n; j++)
                        if (score > vote.Scores[j]) wins[i]++;
                }
                if (n < 2 || best < vote.Floor || best - next < vote.Margin) continue;
                decisive++;
                if (preferred >= 0 && preferred != winner) conflict = true;
                preferred = winner;
            }
            // Pairwise wins are a rank hint only. A tie stays tied for the decision,
            // even though the wire format needs a stable unique rank per choice.
            var ranked = new ReviewChoice[n];
            int rank = 0;
            foreach (int i in Enumerable.Range(0, n).OrderByDescending(i => wins[i])
                .ThenBy(i => request.Choices[i].Rank))
            {
                var c = request.Choices[i];
                ranked[i] = new ReviewChoice(c.Id, c.Label, c.Kind, ++rank);
            }
            var update = new ReviewRequest(request.Id, request.Revision, request.Text, request.Lang,
                request.DeadlineMs, ranked);
            bool agree = !conflict && decisive == votes.Length && decisive >= quorum;
            string reason = agree ? "consensus" : conflict ? "disagreement"
                : decisive < votes.Length ? "uncertain" : "quorum";
            return new ReviewPlan(request, update, agree ? "preview" : "review", reason,
                agree ? request.Choices[preferred].Id : null, decisive, votes.Length, conflict);
        }
    }
}
