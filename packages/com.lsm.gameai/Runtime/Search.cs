using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Threading;
using System.Threading.Tasks;

namespace LSM.GameAI
{
    // Pass only entries the player can currently see. Return IDs, never invented content.
    [Serializable]
    public sealed class SearchRequest
    {
        public string id;
        public string input;
        public GameOption[] entries;
        public int limit = 3;

        public void Validate()
        {
            Rules.Identifier(id, 64, "id");
            if (!Rules.PlainLine(input, 256)) throw new ArgumentException("Invalid search input.");
            if (limit < 1 || limit > 8 || entries == null || entries.Length < 1 || entries.Length > 32)
                throw new ArgumentException("Search needs 1 to 32 entries and a result limit of 1 to 8.");
            var seen = new HashSet<string>(StringComparer.Ordinal);
            foreach (var item in entries)
            {
                if (item == null || !Rules.PlainLine(item.label, 128))
                    throw new ArgumentException("Invalid search entry.");
                Rules.Identifier(item.id, 64, "entry id");
                if (!seen.Add(item.id)) throw new ArgumentException("Duplicate search entry.");
            }
        }

        internal SearchRequest Copy() => new SearchRequest
        {
            id = id, input = input, limit = limit,
            entries = Array.ConvertAll(entries, e => new GameOption { id = e.id, label = e.label })
        };

        internal string[] LiteralMatches()
        {
            var ids = new List<string>();
            string term = input.Trim();
            foreach (var entry in entries)
            {
                if (entry.label.IndexOf(term, StringComparison.OrdinalIgnoreCase) >= 0) ids.Add(entry.id);
                if (ids.Count == limit) break;
            }
            return ids.ToArray();
        }
    }

    public sealed class SearchReply
    {
        public string Id { get; }
        public string[] Matches { get; }
        public ReplyReason Reason { get; }
        public string Source => Reason == ReplyReason.Ok ? "model" : "literal";
        public string Tier => Reason == ReplyReason.Ok ? "intent" : "offline";
        public long ElapsedMs { get; }

        internal SearchReply(SearchRequest request, string[] matches, ReplyReason reason, long elapsedMs)
        {
            Id = request.id;
            Matches = matches ?? request.LiteralMatches();
            Reason = reason;
            ElapsedMs = elapsedMs;
        }
    }

    public sealed partial class GameAIClient
    {
        public async Task<SearchReply> SearchAsync(SearchRequest request, DeploymentTier tier = DeploymentTier.Auto,
            CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            if (request == null) throw new ArgumentNullException(nameof(request));
            if (tier < DeploymentTier.Auto || tier > DeploymentTier.Generate)
                throw new ArgumentOutOfRangeException(nameof(tier));
            request.Validate();
            if (_matching == null || tier == DeploymentTier.Offline)
                return new SearchReply(request, null, ReplyReason.Offline, 0);

            int length = request.input.Length;
            foreach (var item in request.entries) length += item.label.Length;
            if (length > _profile.MaxPromptChars) return new SearchReply(request, null, ReplyReason.PromptTooLong, 0);
            if (Interlocked.CompareExchange(ref _busy, 1, 0) != 0)
                return new SearchReply(request, null, ReplyReason.Busy, 0);
            try
            {
                var clock = Stopwatch.StartNew();
                var snapshot = request.Copy();
                var result = await _matching.FindAsync(snapshot, cancellationToken);
                cancellationToken.ThrowIfCancellationRequested();
                if (result.Reason == ReplyReason.Ok && result.Value.Length == 0)
                    return new SearchReply(snapshot, null, ReplyReason.LowConfidence, clock.ElapsedMilliseconds);
                return new SearchReply(snapshot, result.Value, result.Reason, clock.ElapsedMilliseconds);
            }
            finally { Volatile.Write(ref _busy, 0); }
        }
    }
}
