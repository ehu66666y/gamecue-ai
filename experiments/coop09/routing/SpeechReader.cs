using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using S = LSM.GameAI.Cooperation.SpeechSignals;

namespace LSM.GameAI.Cooperation
{
    /// <summary>One local command stream per actor. Feed only currently permitted candidates.</summary>
    public sealed class SpeechReader
    {
        public sealed class Result
        {
            internal readonly ScopedTurn Receipt;
            readonly string reason, route;
            internal Result(ScopedTurn shown, string detail = null)
            {
                Receipt = shown;
                reason = detail ?? shown.Reason;
                route = shown.Route;
                Token = shown.Token;
                Verb = shown.Verb;
                TargetId = shown.TargetId;
            }
            internal Result(string route, string reason)
            {
                this.route = route;
                this.reason = reason;
                Token = Verb = TargetId = "";
            }
            public string Route => Receipt?.Route ?? route;
            public string Reason => Receipt != null && Receipt.Route != route ? Receipt.Reason : reason;
            public string Token { get; }
            public string Verb { get; }
            public string TargetId { get; }
            public bool CanConfirm => Receipt?.CanConfirm == true;
        }

        const char Verb = '\ue000', Item = '\ue001', Address = '\ue002';
        readonly LiveCommands live;
        readonly SpeechHead head;
        readonly List<(char role, string alias, string key)> vocabulary =
            new List<(char, string, string)>();

        public SpeechReader(SpeechHead head, InteractionSession ledger, IDictionary<string,string[]> verbs,
            string[] addresses = null, int ttl = 300)
        {
            this.head = head ?? throw new ArgumentNullException(nameof(head));
            live = new LiveCommands(ledger, verbs, addresses, ttl);
            foreach (var pair in verbs)
                foreach (var word in pair.Value) vocabulary.Add((Verb, Normalize(word), pair.Key));
            foreach (var word in addresses ?? Array.Empty<string>()) vocabulary.Add((Address, Normalize(word), ""));
        }

        public Result Current { get; private set; }

        public void Invalidate() { Current = null; live.Invalidate(); }
        public bool Confirm(Result shown, TurnContext frame, long tick, Func<Interaction,string> guard) =>
            shown != null && shown == Current && shown.CanConfirm && live.Confirm(shown.Receipt,frame,tick,guard) && Current == shown;
        public bool Settle(Result shown, TurnContext frame, long tick, Func<Interaction,string> guard, Func<Interaction,bool> apply) =>
            shown != null && shown == Current && shown.Receipt != null && live.Settle(shown.Receipt,frame,tick,guard,apply) && Current == shown;

        static string Normalize(string s)
        {
            var text = s.Trim().ToLowerInvariant().Replace('’','\'').Replace('‘','\'')
                .Replace('，',',').Replace('、',',').Replace('。','.').Replace('！','!')
                .Replace('？','?').Replace('　',' ').Replace('；',';').Replace('：',':');
            while (text.Contains("  ")) text = text.Replace("  "," ");
            return text;
        }

        sealed class Span
        {
            internal int Position;
            internal char Role;
            internal string Alias;
            internal readonly HashSet<string> Ids = new HashSet<string>(StringComparer.Ordinal);
        }

        sealed class Utterance
        {
            internal string Line;
            internal readonly List<Span> Names = new List<Span>(), Actions = new List<Span>();
            internal readonly HashSet<string> Targets = new HashSet<string>(StringComparer.Ordinal);
            internal readonly HashSet<string> Verbs = new HashSet<string>(StringComparer.Ordinal);
            internal bool Collision;
        }

        static bool Word(char c) => c >= 'a' && c <= 'z' || c >= '0' && c <= '9' || c == '_';

        // Match whole, literal aliases. A shared form remains a set until the host reader resolves it.
        Utterance Mark(string text, TurnContext context)
        {
            var hits = new Span[text.Length];
            void Tag(char role, string alias, string key)
            {
                if (alias.Length == 0) return;
                for (int i = 0; (i = text.IndexOf(alias,i,StringComparison.Ordinal)) >= 0; ++i)
                {
                    int end = i+alias.Length;
                    if (i > 0 && Word(text[i-1]) && Word(text[i]) ||
                        end < text.Length && Word(text[end-1]) && Word(text[end])) continue;
                    var hit = hits[i];
                    if (hit == null || hit.Alias.Length < alias.Length)
                        hits[i] = hit = new Span { Role = role, Alias = alias };
                    if (hit.Alias.Length != alias.Length) continue;
                    if (role != hit.Role) hit.Role = '\0';
                    hit.Ids.Add(key);
                }
            }
            foreach (var v in vocabulary) Tag(v.role, v.alias, v.key);
            foreach (var item in context.Items)
            {
                Tag(Item, Normalize(item.Label), item.Id);
                foreach (var alias in item.Names) Tag(Item, Normalize(alias), item.Id);
            }
            var line = new StringBuilder(text.Length);
            var u = new Utterance();
            for (int p = 0; p < text.Length;)
            {
                Span hit = hits[p];
                if (hit == null) { line.Append(text[p++]); continue; }
                hit.Position = line.Length;
                line.Append(hit.Role);
                if (hit.Role == '\0' || hit.Ids.Count != 1) u.Collision = true;
                if (hit.Role == Verb)
                {
                    u.Actions.Add(hit);
                    u.Verbs.UnionWith(hit.Ids);
                }
                if (hit.Role == Item)
                {
                    u.Names.Add(hit);
                    if (hit.Ids.Count == 1) u.Targets.Add(hit.Ids.First());
                }
                p += hit.Alias.Length;
            }
            u.Line = line.ToString();
            return u;
        }

        public Result Ask(string input, TurnContext context, long tick, string offeredVerb = "")
        {
            Current = null;
            var first = live.Ask(input, context, tick, offeredVerb);
            if (first.Route != "preview" && first.Route != "none" && first.Route != "clarify" ||
                first.Reason == "invalid" || first.Reason == "timeout" || first.Reason == "alias_collision")
                return Current = new Result(first);
            try
            {
                // Mono and PCRE disagree on ASCII/Han word boundaries. Test on the
                // original line, before a neighboring host alias can hide a veto.
                string text = Normalize(input);
                if (S.MixedStop.IsMatch(text)) return Current = Hold("withdrawn","cancel");
                if (S.MixedMention.IsMatch(text)) return Current = Hold("mention","none");
                return Current = Evaluate(first, Mark(text, context), context, tick, offeredVerb);
            }
            catch (RegexMatchTimeoutException) { return Current = Hold("timeout"); }
        }

        Result Hold(string reason, string route = "clarify")
        {
            live.Invalidate();
            return new Result(route, reason);
        }

        static readonly Regex[] Axes = { S.Left,S.Right,S.ActorNear,S.ActorFar,S.PlayerNear,S.PlayerFar };
        static readonly string[] Queries = { "the leftmost one", "the rightmost one", "the one closest to you",
            "the one farthest from you", "the one closest to me", "the one farthest from me" };
        static readonly string[] Reasons = { "left","right","actor_near","actor_far","player_near","player_far" };

        static double Other(double[] v,int p) =>
            Math.Max(Math.Max(v[p+1],v[p+2]),Math.Max(v[p+3],v[p+4]));

        // A learned score may veto or request a second read. It cannot choose an ID or mint a ticket.
        Result Evaluate(ScopedTurn first, Utterance u, TurnContext context, long tick, string prior)
        {
            var line = u.Line;
            var score = head.Scores(line, prior != "");
            double p = score[0] - Other(score,0), c = score[5] - Other(score,5);
            bool Said(Regex test) => test.IsMatch(line);
            bool Qualified(Span noun)
            {
                string left = line.Substring(0,noun.Position).TrimEnd();
                return !S.Boundary.IsMatch(left) || S.Prefix.IsMatch(left) ||
                    S.MissingTail.IsMatch(line.Substring(noun.Position+1));
            }
            int n = u.Names.Count, a = u.Actions.Count;
            int verbAt = a == 0 ? -1 : u.Actions[a-1].Position;
            int itemAt = n == 0 ? -1 : u.Names[n-1].Position;
            bool several = u.Targets.Count > 1;
            bool dangling = itemAt >= 0 && verbAt > itemAt && S.Dangling.IsMatch(line.Substring(verbAt+1))
                && (a > 1 || S.IncompleteLink.IsMatch(line.Substring(itemAt+1)));
            bool direct = Said(S.Direct), command = Said(S.Explicit), report = Said(S.Report);
            var original = new Result(first);
            // A quotation can contain a perfect command. It is never a new request.
            if (Said(S.Stop)) return Hold("withdrawn","cancel");
            if (Said(S.Refusal) || Said(S.NonDirective))
                return first.Route == "preview" ? Hold("mention","none") : original;
            if (n > 0 && Said(S.LookElsewhere)) return Hold("outside");
            if (first.Route == "preview")
            {
                if (!several && Said(S.Tripwire)) return Hold("veto","none");
                if (!command && !several && p < 1 && Said(S.FixedReport) && !Said(S.Standalone))
                    return Hold("description","none");
                if (!direct && (score[3]-score[0] > 0.2 && score[8] > score[5] ||
                    report && !(p >= 2.5 && (several || Said(S.Standalone)))))
                    return Hold("report","none");
                if (score[2] > score[0]+1 && score[7] > score[5]+1 && Said(S.Reject))
                    return Hold("withdrawn","cancel");
                if (first.Reason == "name")
                {
                    var named = u.Names.Where(x => x.Ids.Contains(first.TargetId)).ToArray();
                    if (named.Length == 0 || Qualified(named[named.Length-1]))
                        return Hold("modifier");
                    if (!several && Said(S.Changed) && (score[9] > score[5]-1 || S.Changed.IsMatch(line.Substring(itemAt+1))))
                        return Hold("incomplete_repair");
                    if (dangling) return Hold("unbound");
                }
                else if (n == 0 && !Said(S.Spatial) && score[9] > score[5]-2) return Hold("weak_axis");
                return original;
            }
            if (Said(S.Tripwire) || !several && Said(S.Reject) || dangling) return original;
            bool none = first.Route == "none";
            if (none && n == 0 && prior != "" && Said(S.Deictic) && !Said(S.Spatial)) return Hold("reference");
            if (!none && score[3]-score[0] > 2 && score[8]-score[5] > 1 &&
                score[3] > score[1]+1 && !direct && Said(S.Context)) return Hold("aside","none");
            switch (first.Reason)
            {
                case "verb_collision": case "unavailable": case "unresolved_order": case "missing_axis":
                case "ambiguous": case "undecided": return original;
            }
            if ((report || p < 1 && Said(S.FixedReport)) && !command &&
                !(several && Said(S.Correction) || prior != "" && p > 3.5 && Said(S.Standalone))) return original;
            if (u.Verbs.Count > 1 || u.Collision) return original;
            string op = a > 0 ? u.Verbs.First() : prior;
            if (op == "" || prior != "" && op != prior) return original;

            Result Recheck(string query, string reason, string target, string axis)
            {
                ScopedTurn fresh = live.Ask(query,context,tick,op);
                if (fresh.Route != "preview" || fresh.Verb != op ||
                    (target != "" ? fresh.TargetId != target : fresh.Reason != axis)) return Hold("unconfirmed");
                return new Result(fresh,reason);
            }
            if (n == 0)
            {
                if (p >= -0.6 && c >= -0.8 && Said(S.Spatial))
                {
                    int axis = -1;
                    for (int i = 0; i < Axes.Length; ++i)
                        if (Said(Axes[i])) { if (axis >= 0) return Hold("axes"); axis = i; }
                    if (axis >= 0) return Recheck(Queries[axis],"axis","",Reasons[axis]);
                }
                if (none && (!Said(S.Context) || command) &&
                    (Said(S.Unresolved) && score[1] > score[3]-0.5 || score[1] > score[3]+1 && Said(S.Referential) || direct)
                    && Math.Max(score[2],score[3]) < Math.Max(score[0],score[1])+2) return Hold("unspecified");
                return original;
            }
            var last = u.Names[n-1];
            if (several)
            {
                if (u.Targets.Count == 2 && p > 0 && c > -0.3 && !Said(S.Alternate) &&
                    (Said(S.Correction) || itemAt > verbAt && verbAt > u.Names[0].Position && p > 2 && c > 1.5 && Said(S.Switch)))
                {
                    if (u.Names[0].Ids.SetEquals(last.Ids) || Qualified(last)) return original;
                    return Recheck(last.Alias,"amended",last.Ids.First(),"");
                }
                if (none && Said(S.Unresolved) && (Said(S.Alternate) || score[1] >= score[3])) return Hold("several");
                return original;
            }
            if (n == 1 && a <= 1 && p > 0 && c > 0 && !Qualified(last) && !Said(S.Correction) &&
                !(p < 1.25 && !command && Said(S.Context)) && (direct || prior != "" && Said(S.Standalone) || p > 2 && c > 2))
                return Recheck(last.Alias,"direct",last.Ids.First(),"");
            return original;
        }
    }
}
