using System;
using System.Diagnostics;
using System.Threading;
using System.Threading.Tasks;

namespace LSM.GameAI
{
    public enum ControlMode { Fast, Auto, Review }

    // For hosts with their own async generators. The game still validates and commits a proposal.
    public sealed class ControlPanel
    {
        private readonly InferenceSlot[] _slots;
        private int _busy;

        public ControlPanel(IGameModel[] models, GameProfile profile = null)
        {
            if (models == null || models.Length < 1 || models.Length > 5)
                throw new ArgumentException("Provide 1–5 independent model adapters.");
            _slots = new InferenceSlot[models.Length];
            for (int i = 0; i < models.Length; i++)
            {
                if (models[i] == null || Array.IndexOf(models, models[i]) != i)
                    throw new ArgumentException("Missing or duplicate adapter.");
                _slots[i] = new InferenceSlot(models[i], null, profile ?? GameProfile.Pocket);
            }
        }

        public async Task<ControlReview> ProposeAsync(ControlRequest request, ControlMode mode = ControlMode.Auto,
            int budgetMs = 16, CancellationToken cancellationToken = default)
        {
            var clock = Stopwatch.StartNew();
            cancellationToken.ThrowIfCancellationRequested();
            if (request == null) throw new ArgumentNullException(nameof(request));
            if (mode < ControlMode.Fast || mode > ControlMode.Review)
                throw new ArgumentOutOfRangeException(nameof(mode));
            if (budgetMs < 1 || budgetMs > 2000) throw new ArgumentOutOfRangeException(nameof(budgetMs));
            var cue = request.ToCue();
            var snapshot = request.Copy();
            var first = Array.Empty<string>();
            var second = Array.Empty<string>();
            ControlReview Finish(ReplyReason reason, string id = null)
            {
                cancellationToken.ThrowIfCancellationRequested();
                var reply = new GameReply(cue, id ?? cue.fallback, reason, clock.ElapsedMilliseconds,
                    reason == ReplyReason.Ok ? "generate" : "offline");
                return new ControlReview(new ControlReply(snapshot, reply), first, second);
            }

            if (snapshot.ShouldHalt()) return Finish(ReplyReason.Halted);
            if (Interlocked.CompareExchange(ref _busy, 1, 0) != 0) return Finish(ReplyReason.Busy);
            try
            {
                int count = mode == ControlMode.Fast ? 1 : _slots.Length;
                async Task<string[]> Round()
                {
                    var work = new Task<(string Value, ReplyReason Reason)>[count];
                    for (int i = 0; i < count; i++)
                    {
                        int remaining = budgetMs - (int)clock.ElapsedMilliseconds;
                        if (remaining <= 0) work[i] = Task.FromResult(((string)null, ReplyReason.Timeout));
                        else work[i] = _slots[i].AttemptAsync(cue, remaining, cancellationToken);
                    }
                    var results = await Task.WhenAll(work).ConfigureAwait(false);
                    return Array.ConvertAll(results, r => r.Reason == ReplyReason.Ok ? r.Value : null);
                }

                first = await Round();
                if (clock.ElapsedMilliseconds >= budgetMs) return Finish(ReplyReason.Timeout);
                bool unanimous = first[0] != null && Array.TrueForAll(first, v => v == first[0]);
                if (mode == ControlMode.Fast || (mode == ControlMode.Auto && unanimous))
                    return unanimous ? Finish(ReplyReason.Ok, first[0]) : Finish(ReplyReason.InvalidOutput);
                // Never start a second full generation if the first already consumed the remaining budget.
                if (2 * clock.Elapsed.TotalMilliseconds >= budgetMs) return Finish(ReplyReason.LowConfidence);
                bool zh = string.IsNullOrEmpty(cue.language) || cue.language.StartsWith("zh", StringComparison.OrdinalIgnoreCase);
                cue.instruction = zh
                    ? $"复核是否为当下的明确指令，并核对目的地。询问、转述、否定、条件或有歧义时选 {cue.fallback}。"
                    : $"Check for a direct command now and verify its target. For questions, quotes, negations, conditions or ambiguity choose {cue.fallback}.";
                Array.Reverse(cue.options);
                second = await Round();
                if (clock.ElapsedMilliseconds >= budgetMs) return Finish(ReplyReason.Timeout);
                foreach (string choice in first)
                {
                    if (choice == null) continue;
                    int matches = 0;
                    foreach (string check in second)
                        if (check == choice) matches++;
                    if (matches * 2 > count) return Finish(ReplyReason.Ok, choice);
                }
                return Finish(ReplyReason.LowConfidence);
            }
            finally { Volatile.Write(ref _busy, 0); }
        }
    }

    public sealed class ControlReview
    {
        public ControlReply Proposal { get; }
        public string[] FirstVotes { get; }
        public string[] ReviewVotes { get; }
        public bool RequiresConfirmation => Proposal.Action != "idle" && Proposal.Action != "stop";

        internal ControlReview(ControlReply proposal, string[] firstVotes, string[] reviewVotes)
        {
            Proposal = proposal;
            FirstVotes = firstVotes;
            ReviewVotes = reviewVotes;
        }
    }
}
