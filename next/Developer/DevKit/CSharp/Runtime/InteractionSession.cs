using System;
using System.Collections.Generic;
using System.Linq;

namespace LSM.GameAI
{
    // Construct only after the host has checked perception and permissions.
    public sealed class ObservedItem
    {
        public string Id { get; }
        public long Generation { get; }
        public string Label { get; }
        public IReadOnlyList<string> Verbs { get; }
        public IReadOnlyList<string> Tags { get; }
        public IReadOnlyList<string> Names { get; }
        public float Distance { get; }
        public float Alignment { get; }

        // Bound to this immutable observation. Names has a defensive copy.
        // No input, result, authority or data from another frame is stored.
        IReadOnlyList<string> literalNames, publicNames;
        internal IReadOnlyList<string> LiteralNames => ReadWords(ref literalNames,false);
        internal IReadOnlyList<string> PublicNames => ReadWords(ref publicNames,true);

        IReadOnlyList<string> ReadWords(ref IReadOnlyList<string> slot, bool dictionary)
        {
            var current = System.Threading.Volatile.Read(ref slot);
            if (current != null) return current;
            var next = new string[Names.Count+1];
            for (int i=0; i<next.Length; i++)
            {
                var raw = i==0 ? Label : Names[i-1];
                next[i] = dictionary ? Cooperation.SpeechGlossary.Fold(raw) : CommandLanguage.Normalize(raw);
            }
            var readOnly = Array.AsReadOnly(next);
            return System.Threading.Interlocked.CompareExchange(ref slot,readOnly,null) ?? readOnly;
        }

        public ObservedItem(string id, long generation, string label, string[] verbs, string[] tags,
            string[] names = null, float distance = 0, float alignment = 0)
        {
            Rules.Identifier(id, 64, nameof(id));
            if (generation < 1 || !Rules.PlainLine(label, 128) || verbs == null || verbs.Length < 1 ||
                verbs.Length > 32 || tags == null || tags.Length > 32 || !(distance >= 0 && distance < float.PositiveInfinity)
                || !(alignment >= -1 && alignment <= 1)) throw new ArgumentException("Invalid observation.");
            names = names ?? Array.Empty<string>();
            if (names.Length > 16 || names.Any(n => !Rules.PlainLine(n, 64))) throw new ArgumentException("Invalid name.");
            foreach (var key in verbs.Concat(tags)) Rules.Identifier(key, 64, "tag or verb");
            Id = id;
            Generation = generation;
            Label = label;
            Verbs = Array.AsReadOnly(verbs.ToArray());
            Tags = Array.AsReadOnly(tags.ToArray());
            Names = Array.AsReadOnly(names.ToArray());
            Distance = distance;
            Alignment = alignment;
        }
    }

    public sealed class Interaction
    {
        public string Actor { get; }
        public long Epoch { get; }
        public long Revision { get; }
        public long Tick { get; }
        public long Expires { get; }
        public string Token { get; }
        public IReadOnlyList<ObservedItem> Items { get; }
        public IReadOnlyList<string> Options { get; internal set; } = Array.Empty<string>();
        public ObservedItem Target { get; internal set; }
        public string Verb { get; internal set; }
        public string State { get; internal set; } = "observed";
        public string Reason { get; internal set; }
        public long? FinishedAt { get; internal set; }

        internal Interaction(string actor, long epoch, long revision, long tick, long until,
            string session, long serial, ObservedItem[] items)
        {
            Actor = actor;
            Epoch = epoch;
            Revision = revision;
            Tick = tick;
            Expires = until;
            Token = session + "." + epoch + "." + serial;
            Items = Array.AsReadOnly(items);
        }
    }

    // One ledger per game world. Keep it on the game thread. Callbacks cannot re-enter it.
    public sealed class InteractionSession
    {
        private readonly Dictionary<string, Interaction> active = new Dictionary<string, Interaction>();
        private readonly Dictionary<string, long> revisions = new Dictionary<string, long>();
        private readonly Dictionary<string, Interaction> claims = new Dictionary<string, Interaction>();
        // Keep displayed tokens distinct even when a second world starts
        // at the same epoch. In-process checks still require object identity.
        private readonly string session = Guid.NewGuid().ToString("N").Substring(0, 24);
        private long epoch, serial, now;
        private bool inside;

        public InteractionSession(long epoch) => Reset(epoch);
        public long Epoch => epoch;
        internal long Now => now;

        public void Reset(long newEpoch)
        {
            if (inside || newEpoch <= epoch) throw new ArgumentException("Expected a fresh save epoch.");
            foreach (var request in active.Values.ToArray()) End(request, "cancelled", "reload");
            revisions.Clear();
            epoch = newEpoch;
            now = serial = 0;
        }

        public void Advance(long tick)
        {
            if (inside || tick < now) throw new InvalidOperationException("Invalid simulation step.");
            now = tick;
            if (active.Count == 0) return;
            List<Interaction> expired = null;
            foreach (var item in active.Values)
                if (item.Expires <= now) (expired ??= new List<Interaction>()).Add(item);
            if (expired != null)
                foreach (var item in expired) End(item, "cancelled", "expired");
        }

        public Interaction Observe(string actor, long tick, ObservedItem[] visible, int ttl = 300)
        {
            Advance(tick);
            Rules.Identifier(actor, 64, nameof(actor));
            if (ttl < 1 || ttl > 36000 || active.ContainsKey(actor) || visible == null || visible.Length > 128 ||
                visible.Any(v => v == null) || visible.Select(v => v.Id).Distinct().Count() != visible.Length)
                throw new ArgumentException("Invalid snapshot or actor already has an open attempt.");
            revisions.TryGetValue(actor, out var revision);
            var item = new Interaction(actor, epoch, revision + 1, now, checked(now + ttl), session, ++serial, visible.ToArray());
            revisions[actor] = item.Revision;
            active.Add(actor, item);
            return item;
        }

        private bool Current(Interaction item, string state = null) =>
            !inside && item != null && (state == null || item.State == state) &&
            active.TryGetValue(item.Actor, out var live) && ReferenceEquals(item, live);

        public bool Propose(Interaction item, string verb, string[] ids, bool clarify = false)
        {
            if (!Current(item, "observed") || ids == null || ids.Length < 1 || ids.Length > 32 ||
                ids.Distinct().Count() != ids.Length ||
                ids.Any(id => !item.Items.Any(obj => obj.Id == id && obj.Verbs.Contains(verb)))) return false;
            item.Verb = verb;
            item.Options = Array.AsReadOnly(ids.ToArray());
            item.State = "clarify";
            return clarify || ids.Length > 1 || Choose(item, ids[0]);
        }

        public bool Choose(Interaction item, string id)
        {
            if (!Current(item, "clarify") || !item.Options.Contains(id)) return false;
            item.Target = item.Items.Single(v => v.Id == id);
            item.State = "preview";
            return true;
        }

        private void End(Interaction item, string state, string reason)
        {
            if (item.Target != null && claims.TryGetValue(item.Target.Id, out var owner) && owner == item)
                claims.Remove(item.Target.Id);
            active.Remove(item.Actor);
            item.State = state;
            item.Reason = reason;
            item.FinishedAt = now;
        }

        public bool Cancel(Interaction item)
        {
            if (!Current(item)) return false;
            End(item, "cancelled", "cancelled");
            return true;
        }

        public bool Fail(Interaction item, string reason)
        {
            if (!Current(item, "running")) return false;
            Rules.Identifier(reason, 64, nameof(reason));
            End(item, "failed", reason);
            return true;
        }

        // Return an empty string only after rechecking generation, verb, actor and live permissions.
        private bool Allowed(Interaction item, Func<Interaction, string> check, string rejected)
        {
            inside = true;
            try
            {
                var result = check?.Invoke(item) ?? "unavailable";
                if (result.Length == 0) return true;
                Rules.Identifier(result, 64, "reason");
                End(item, rejected, result);
                return false;
            }
            catch
            {
                End(item, rejected, "unavailable");
                throw;
            }
            finally { inside = false; }
        }

        public bool Confirm(Interaction item, Func<Interaction, string> check)
        {
            if (!Current(item, "preview") || !Allowed(item, check, "blocked")) return false;
            if (claims.ContainsKey(item.Target.Id))
            {
                End(item, "blocked", "busy");
                return false;
            }
            claims.Add(item.Target.Id, item);
            item.State = "running";
            return true;
        }

        public bool Settle(Interaction item, Func<Interaction, string> check, Func<Interaction, bool> applyAndVerify)
        {
            if (!Current(item, "running") || !Allowed(item, check, "failed")) return false;
            inside = true;
            bool observed = false;
            try
            {
                observed = applyAndVerify?.Invoke(item) == true;
                return observed;
            }
            finally
            {
                End(item, observed ? "succeeded" : "failed", observed ? "verified" : "unverified");
                inside = false;
            }
        }
    }
}
