using System;
using System.Collections.Generic;
using System.Collections.ObjectModel;
using System.Diagnostics;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;

namespace LSM.GameAI
{
    public enum TurnPolicy { Standard, Scoped, Grounded, Scene }

    // The host supplies only visible, authorized objects. Distances use the same unit.
    public sealed class TurnContext
    {
        public string Actor { get; }
        public long Revision { get; }
        public IReadOnlyList<ObservedItem> Items { get; }
        public IReadOnlyDictionary<string, float> PlayerDistances { get; }
        // Optional horizontal coordinates in a shared room frame. +X is right.
        public IReadOnlyDictionary<string, float> Horizontal { get; }
        public bool EffortByDistance { get; }
        readonly Dictionary<string, ObservedItem> byId;

        public TurnContext(string actor, long revision, ObservedItem[] items,
            IReadOnlyDictionary<string, float> playerDistances = null)
            : this(actor, revision, items, playerDistances, null) { }

        public TurnContext(string actor, long revision, ObservedItem[] items,
            IReadOnlyDictionary<string, float> playerDistances, IReadOnlyDictionary<string, float> horizontal,
            bool effortByDistance = true)
        {
            Rules.Identifier(actor, 64, nameof(actor));
            if (revision < 0 || items == null || items.Length > 128)
                throw new ArgumentException("Invalid context.");
            // Validate membership once. Subsequent guards compare by immutable ID
            // in linear time, even when the host returns a different sort order.
            byId = new Dictionary<string, ObservedItem>(items.Length, StringComparer.Ordinal);
            foreach (var item in items)
            {
                if (item == null || byId.ContainsKey(item.Id)) throw new ArgumentException("Invalid context.");
                byId.Add(item.Id, item);
            }
            var distances = new Dictionary<string, float>();
            if (playerDistances != null)
                foreach (var pair in playerDistances)
                {
                    if (!byId.ContainsKey(pair.Key) || !(pair.Value >= 0 && pair.Value < float.PositiveInfinity))
                        throw new ArgumentException("Invalid player distance.");
                    distances.Add(pair.Key, pair.Value);
                }
            var axis = new Dictionary<string, float>();
            if (horizontal != null)
                foreach (var pair in horizontal)
                {
                    if (!byId.ContainsKey(pair.Key) || !(Math.Abs(pair.Value) < float.PositiveInfinity))
                        throw new ArgumentException("Invalid horizontal coordinate.");
                    axis.Add(pair.Key, pair.Value);
                }
            Actor = actor;
            Revision = revision;
            Items = Array.AsReadOnly(items.ToArray());
            PlayerDistances = new ReadOnlyDictionary<string, float>(distances);
            Horizontal = new ReadOnlyDictionary<string, float>(axis);
            EffortByDistance = effortByDistance;
        }

        internal bool Matches(TurnContext other)
        {
            if (ReferenceEquals(this, other)) return true;
            if (other == null || Actor != other.Actor || Revision != other.Revision ||
                Items.Count != other.Items.Count || PlayerDistances.Count != other.PlayerDistances.Count ||
                Horizontal.Count != other.Horizontal.Count || EffortByDistance != other.EffortByDistance)
                return false;
            foreach (var item in Items)
            {
                if (!other.byId.TryGetValue(item.Id, out var live) || live.Generation != item.Generation || live.Distance != item.Distance ||
                    live.Alignment != item.Alignment || live.Label != item.Label ||
                    !live.Verbs.SequenceEqual(item.Verbs) || !live.Tags.SequenceEqual(item.Tags) ||
                    !live.Names.SequenceEqual(item.Names)) return false;
            }
            return PlayerDistances.All(p => other.PlayerDistances.TryGetValue(p.Key, out float d) && d == p.Value)
                && Horizontal.All(p => other.Horizontal.TryGetValue(p.Key, out float x) && x == p.Value);
        }
    }

    // A reviewer may agree with the suggestion or abstain. It receives no receipt.
    public sealed class TurnReview
    {
        public string Input { get; }
        public string Verb { get; }
        public string SuggestedId { get; }
        public IReadOnlyList<ObservedItem> Options { get; }

        internal TurnReview(string input, string verb, string suggestion, ObservedItem[] options)
        {
            Input = input;
            Verb = verb;
            SuggestedId = suggestion;
            Options = Array.AsReadOnly(options);
        }
    }

    public sealed class ScopedTurn
    {
        internal ScopedTurn() { }
        public long Ticket { get; internal set; }
        public string Route { get; internal set; }
        public string Reason { get; internal set; } = "";
        public string Verb { get; internal set; } = "";
        public string TargetId { get; internal set; } = "";
        public string Token { get; internal set; } = "";
        public string Text { get; internal set; } = "";
        public string Fact { get; internal set; } = "";
        public bool CanConfirm { get; internal set; }
        public bool Dispatched { get; internal set; }
        public double ReturnMs { get; internal set; }
        public double ElapsedMs { get; internal set; }
    }

    /// <summary>
    /// Capture the exact preview displayed on pointer down. Releasing supplies
    /// at most one ticket to the host, which must still call Confirm.
    /// </summary>
    public sealed class ConfirmationPress
    {
        ScopedTurn pressed;
        public void Begin(ScopedTurn displayed) => pressed = displayed?.CanConfirm == true ? displayed : null;
        public void Cancel() => pressed = null;
        public ScopedTurn Release(ScopedTurn current)
        {
            var ticket = pressed;
            pressed = null;
            return ticket?.CanConfirm == true && ReferenceEquals(ticket, current) ? ticket : null;
        }
    }

    // One instance per character. The host drives every public call on the game thread.
    // Only the review delegate runs in the background and receives an immutable snapshot.
    public sealed partial class ScopedTurns
    {
        readonly InteractionSession ledger;
        readonly TurnPolicy policy;
        readonly SideDialogue dialogue;
        readonly Func<TurnReview, CancellationToken, Task<string>> reviewer;
        readonly int budget, ttl;
        readonly Stopwatch watch = new Stopwatch();
        TurnContext snapshot;
        Interaction receipt;
        CancellationTokenSource stop;
        Task<string> work;
        Task retiring;
        string suggestion;
        long serial;
        bool inCallback;

        public ScopedTurn Current { get; private set; }

        public ScopedTurns(InteractionSession session, TurnPolicy policy = TurnPolicy.Standard,
            SideDialogue dialogue = null, Func<TurnReview, CancellationToken, Task<string>> reviewer = null,
            int budgetMs = 120, int ttl = 300)
        {
            ledger = session ?? throw new ArgumentNullException(nameof(session));
            if (policy != TurnPolicy.Standard && policy != TurnPolicy.Scoped && policy != TurnPolicy.Grounded && policy != TurnPolicy.Scene)
                throw new ArgumentOutOfRangeException(nameof(policy));
            if (budgetMs < 1 || budgetMs > 3000) throw new ArgumentOutOfRangeException(nameof(budgetMs));
            if (ttl < 1 || ttl > 36000) throw new ArgumentOutOfRangeException(nameof(ttl));
            this.policy = policy;
            this.dialogue = dialogue;
            this.reviewer = reviewer;
            budget = budgetMs;
            this.ttl = ttl;
        }

        void DropReview()
        {
            if (stop == null) return;
            var cancel = stop;
            var previous = work;
            stop = null;
            work = null;
            suggestion = null;
            if (previous.IsCompleted) cancel.Dispose();
            else
            {
                // Arbitrary provider cancellation handlers must not hold up the frame.
                retiring = Task.Run(async () =>
                {
                    try { cancel.Cancel(); }
                    catch (AggregateException) { }
                    await previous.ConfigureAwait(false);
                    cancel.Dispose();
                });
            }
        }

        void Release()
        {
            DropReview();
            if (Current != null) Current.CanConfirm = false;
            if (receipt != null) ledger.Cancel(receipt);
            receipt = null;
            snapshot = null;
        }

        void Guard()
        {
            if (inCallback) throw new InvalidOperationException("A receipt callback cannot re-enter its session.");
        }

        public void Invalidate()
        {
            Guard();
            Release();
            offerVerb = null;
            offerIds = null;
            Current = null;
            dialogue?.Invalidate();
        }

        ScopedTurn Reply(string route, string reason, DialogueTurn aside = null)
        {
            if (Current != null) Current.CanConfirm = false;
            double elapsed = watch.Elapsed.TotalMilliseconds;
            return Current = new ScopedTurn
            {
                Ticket = ++serial, Route = route, Reason = reason, CanConfirm = route == "preview",
                Token = receipt?.Token ?? "", TargetId = route == "preview" ? receipt.Target.Id : "",
                Verb = receipt?.Verb ?? "", Text = aside?.Text ?? "", Fact = aside?.Fact ?? "",
                Dispatched = route == "pending", ReturnMs = elapsed, ElapsedMs = elapsed
            };
        }

        ScopedTurn Stale()
        {
            Release();
            offerVerb = null;
            offerIds = null;
            return Reply("stale", "context_changed");
        }

        bool Live(TurnContext context, long tick)
        {
            ledger.Advance(tick);
            return receipt != null && snapshot.Matches(context) &&
                   (receipt.State == "clarify" || receipt.State == "preview" || receipt.State == "running");
        }

        bool Offer(TurnContext context, long tick, string verb, string[] ids)
        {
            Release();
            if (ids == null || ids.Length == 0 || ids.Length > 32) return false;
            receipt = ledger.Observe(context.Actor, tick, context.Items.ToArray(), ttl);
            snapshot = context;
            if (ledger.Propose(receipt, verb, ids, true)) return true;
            Release();
            return false;
        }

        public ScopedTurn Begin(TurnContext context, long tick, string verb, string[] optionIds)
        {
            Guard();
            watch.Restart();
            if (context == null) throw new ArgumentNullException(nameof(context));
            Rules.Identifier(verb, 64, nameof(verb));
            ledger.Advance(tick);
            bool offered = Offer(context, tick, verb, optionIds);
            if (policy == TurnPolicy.Grounded || policy == TurnPolicy.Scene)
            {
                offerVerb = receipt?.Verb;
                offerIds = receipt?.Options;
            }
            return offered ? Reply("clarify", "offer") : Reply("stale", "unavailable");
        }

        ScopedTurn Choose(string id, string reason)
        {
            return ledger.Choose(receipt, id) ? Reply("preview", reason) : Stale();
        }

        ScopedTurn Review(string input, ObservedItem[] options, string id)
        {
            if (reviewer == null) return Choose(id, "effort");
            // A provider ignoring cancellation cannot accumulate multiple in-flight jobs for one actor.
            if (retiring != null && !retiring.IsCompleted) return Reply("clarify", "review_busy");
            retiring = null;
            var request = new TurnReview(input, receipt.Verb, id, options);
            suggestion = id;
            stop = new CancellationTokenSource(budget);
            var token = stop.Token;
            work = Task.Run(async () =>
            {
                try
                {
                    token.ThrowIfCancellationRequested();
                    return await reviewer(request, token).ConfigureAwait(false);
                }
                catch (Exception) { return null; }
            });
            return Reply("pending", "review");
        }

        public ScopedTurn Poll(TurnContext context, long tick)
        {
            Guard();
            if (receipt == null) return Current;
            if (!Live(context, tick)) return Stale();
            if (work == null) return Current;
            bool late = watch.Elapsed.TotalMilliseconds >= budget || stop.IsCancellationRequested;
            if (!late && !work.IsCompleted) return Current;
            string proposed = suggestion;
            string answer = late ? null : work.GetAwaiter().GetResult();
            var first = Current;
            DropReview();
            var final = late ? Reply("timeout", "budget") :
                answer == proposed ? Choose(proposed, "agreed") :
                Reply("clarify", answer == null ? "unavailable" : "disagreed");
            final.ReturnMs = first.ReturnMs;
            final.Dispatched = true;
            return final;
        }

        public ScopedTurn Ask(string input, TurnContext context, long tick)
        {
            Guard();
            ledger.Advance(tick);
            watch.Restart();
            DropReview();
            if (context == null || (receipt != null && !Live(context, tick))) return Stale();
            if (policy == TurnPolicy.Scene) return AskScene(input, context, tick);
            if (policy == TurnPolicy.Grounded) return AskGrounded(input, context, tick);
            if (receipt?.State == "running") return InterruptLegacy(input);
            // A later utterance must never confirm the previous preview. Keep its original choices.
            if (receipt?.State == "preview" && !Offer(context, tick, receipt.Verb, receipt.Options.ToArray()))
                return Stale();
            if (!Rules.PlainLine(input, 256)) return Reply("clarify", "invalid_input");
            string text = input.Trim().ToLowerInvariant().Replace('’', (char)39);
            if (Reported(text)) return Reply("none", "reported");
            if (Has(text, "should i", "what if", "假如", "是不是要", "要不要", "如果我"))
                return Reply("clarify", "hypothetical");
            var clause = FinalClause(text);
            if (Withdrawal(clause))
            {
                Release();
                return Reply("cancel", "withdrawn");
            }
            var aside = dialogue?.Turn(input, context.Actor, receipt != null);
            if (aside?.Route == "cancel" && clause == text)
            {
                Release();
                return Reply("cancel", "withdrawn");
            }
            if (aside?.Fact.Length > 0 || Question(clause))
                return Reply("aside", aside?.Source ?? "unknown", aside);
            string task = TaskVerb(clause, context);
            if (task == "") return Reply("clarify", "conflicting_tasks");
            // Naming an object outside the active offer cannot select a different singleton.
            string requested = task ?? receipt?.Verb;
            if (requested != null && context.Items.Any(i => Named(i, clause) &&
                (!i.Verbs.Contains(requested) || (requested == receipt?.Verb && !receipt.Options.Contains(i.Id)))))
                return Reply("clarify", "outside_offer");
            if (task != null && task != receipt?.Verb)
            {
                var allowed = context.Items.Where(i => i.Verbs.Contains(task)).Select(i => i.Id).ToArray();
                if (allowed.Length == 0 || allowed.Length > 32) return Reply("clarify", "unavailable");
                if (!Offer(context, tick, task, allowed)) return Stale();
            }
            if (receipt == null) return Reply("aside", aside?.Source ?? "unknown", aside);
            var options = receipt.Items.Where(i => receipt.Options.Contains(i.Id)).ToArray();
            return Resolve(input, clause, options, task != null, aside);
        }

        static bool Indirect(string line) =>
            Has(line, "should i", "what if", "if i", "i might", "假如", "是不是要", "要不要", "如果我",
                "不要取消", "别取消", "不想取消", "不要停", "别停", "不用停", "don't cancel", "do not cancel",
                "不要撤销", "别撤销", "不想撤销", "不要作废", "别作废", "不想停", "不想停下",
                "don't abort", "do not abort", "don't undo", "do not undo",
                "don't want to stop", "do not want to stop", "don't stop", "do not stop", "don't want to cancel", "do not want to cancel");

        // Only a separate instruction outside a report or quote may revoke the claim.
        static string LiveClause(string line)
        {
            bool report = Reported(line);
            char close = '\0';
            int start = -1;
            for (int i = 0; i < line.Length; ++i)
            {
                char c = line[i];
                if (close != '\0')
                {
                    if (c == close) { close = '\0'; start = i + 1; }
                    continue;
                }
                int mark = "“「『\"‘'".IndexOf(c);
                if (c == '\'' && i > 0 && char.IsLetterOrDigit(line[i - 1])) continue;
                if (mark >= 0) { close = "”」』\"''"[mark]; report = true; }
                else if (",，;；.。!！?？".IndexOf(c) >= 0) start = i + 1;
            }
            if (!report && !Indirect(line)) return line;
            if (close != '\0' || start < 0) return "";
            string tail = line.Substring(start).Trim();
            if (Reported(tail) || Indirect(tail)) return "";
            return !report || Has(tail, "现在", "但我", "请你", "听我的", "but i",
                "now", "i want to", "please") ? tail : "";
        }

        ScopedTurn InterruptLegacy(string input)
        {
            if (!Rules.PlainLine(input, 256))
            {
                Release();
                return Reply("clarify", "invalid_input");
            }
            string line = LiveClause(input.Trim().ToLowerInvariant().Replace('’', (char)39)
                .TrimEnd('!', '！', '.', '。'));
            if (line == "") return Current;
            bool stop = Withdrawal(line) || Has(line, "撤销", "作废", "停手", "别继续", "abort", "undo", "revoke", "call it off")
                || line == "停" || line == "先停" || line == "等一下";
            if (!stop)
            {
                if (Question(line)) return Current;
                bool change = Has(line, "改成", "改为", "换成", "改拿", "改选", "switch to",
                    "change to", "change it to", "make that");
                if (!change && !(FinalClause(line) != line && receipt.Items.Any(i => Named(i, line)))) return Current;
            }
            // Revoke the claim before replying. A correction cannot authorize a replacement.
            Release();
            return stop ? Reply("cancel", "withdrawn") : Reply("clarify", "interrupted");
        }

        // A partial alias can belong to a different object, even if the
        // host has allowed only one. Validate the argument as a whole.
        static string PlainTask(string line)
        {
            line = line.TrimEnd('!', '！', '.', '。', ' ', ',', '，');
            if (line.EndsWith(" please", StringComparison.Ordinal))
                line = line.Substring(0, line.Length - 7).TrimEnd(',', ' ');
            if (line.StartsWith("please ", StringComparison.Ordinal)) line = line.Substring(7).TrimStart();
            return line;
        }

        static bool MatchesArgument(ObservedItem item, string verb, string clause)
        {
            string line = PlainTask(clause);
            string prefix = verb.ToLowerInvariant() + " ";
            int start = line.IndexOf(prefix, StringComparison.Ordinal);
            if (start < 0)
            {
                string[] variants = verb == "open" ? new[] { "打开" } :
                    verb == "visit" ? new[] { "go to ", "lead me ", "take me to ", "walk to ", "head to " } :
                    verb == "bring" ? new[] { "pass me ", "get me ", "fetch ", "hand me " } : Array.Empty<string>();
                foreach (string variant in variants)
                {
                    start = line.IndexOf(variant, StringComparison.Ordinal);
                    if (start >= 0) { prefix = variant; break; }
                }
                if (start < 0) return true;
            }
            string arg = line.Substring(start + prefix.Length).Trim();
            if (verb == "bring" && arg.EndsWith(" to me", StringComparison.Ordinal))
                arg = arg.Substring(0, arg.Length - 6).TrimEnd();
            if (arg.StartsWith("the ", StringComparison.Ordinal)) arg = arg.Substring(4).TrimStart();
            bool Matches(string name) => arg.Equals(name.Trim(), StringComparison.OrdinalIgnoreCase);
            return Matches(item.Id) || Matches(item.Label) || item.Names.Any(Matches);
        }

        static bool Has(string text, params string[] terms)
        {
            foreach (var term in terms) if (Affordances.Contains(text, term)) return true;
            return false;
        }

        static bool Reported(string text) =>
            Has(text, "他说", "她说", "你说过", "听说", "听见", "上次", "昨天", "之前说", "小时候", "转述",
                "回忆", "还记得", "台词", "字幕", "曾经", "当时", "他说过", "她喊", "我记得",
                "he said", "she said", "they said", "you said", "i remember", "yesterday", "last time",
                "used to", "i heard", "i recall", "someone said", "friend said", "my friend told me",
                "the line", "the quote", "朋友说", "有人说", "旁白", "听到") ||
            text.IndexOfAny(new[] { '"', '“', '”', '「', '」' }) >= 0;

        static bool Withdrawal(string text) =>
            Has(text, "停下", "停一", "别去", "别拿", "放下", "不要", "不用", "不用了", "算了", "取消", "撤回",
                "打住", "别给", "不借", "不去了", "不需要", "别动", "不想要", "别带", "别生火", "不许",
                "别换", "别改", "不要了",
                "cancel", "stop", "never mind", "nevermind", "forget it", "no thanks", "neither", "leave both",
                "don't", "do not", "dont", "no need", "hold on", "wait", "changed my mind", "skip it",
                "not anymore", "no longer", "don't bother", "i'll pass", "leave it", "call it off") ||
            text.TrimEnd('!', '?', '。', '！', '.', '？', ',', '，') == "no";

        static bool Question(string text) =>
            Has(text, "早饭", "早餐", "吃什么", "天气", "明天", "笑话", "你好", "谁的", "为什么", "是谁", "什么颜色",
                "hello", "breakfast", "forecast", "weather", "joke", "what is", "what's", "who", "whose", "why",
                "where is", "which color", "which colour");

        string FinalClause(string text)
        {
            int end = 0;
            var markers = policy == TurnPolicy.Standard ? new[] { "switch to", "改成", "换成" } :
                new[] { "switch to", "不对", "改成", "改拿", "说错了", "换成", "我是说", "还是要",
                         "更正", "而是", "算了，改", "i mean", "actually", "make that", "scratch that",
                         "correction", "i meant", "instead bring", "on second thought", "no,", "no，" };
            foreach (var phrase in markers)
            {
                int pos = text.LastIndexOf(phrase, StringComparison.Ordinal);
                if (pos < 0 || pos + phrase.Length == text.Length || !Affordances.Contains(text, phrase)) continue;
                var prefix = text.Substring(0, pos);
                int boundary = prefix.LastIndexOfAny(new[] { ',', '，', ';', '；', '。', '.', '!' });
                if (Has(prefix.Substring(boundary + 1), "not", "don't", "dont", "never", "不要", "别", "不许"))
                    continue;
                end = Math.Max(end, pos + phrase.Length);
            }
            if (end > 0) return text.Substring(end).TrimStart(' ', ',', '，', ':', '：');
            if (policy == TurnPolicy.Standard) return text;
            // Exclusion applies to the named first clause only. Pure negatives never pick the other item.
            int split = text.IndexOfAny(new[] { ',', '，', ';', '；', '。' });
            if (split > 0 && Has(text.Substring(0, split), "not", "don't", "do not", "不是", "不要", "别拿"))
            {
                string rest = text.Substring(split + 1).Trim();
                if (Has(rest, "给我", "拿", "要", "选", "带", "bring", "get", "give", "take", "instead", "please"))
                    return rest;
            }
            return text;
        }

        static string TaskVerb(string text, TurnContext context)
        {
            string verb = null;
            bool Pick(string next)
            {
                if (verb != null && next != verb) return false;
                verb = next;
                return true;
            }
            if (Has(text, "bring", "pass me", "fetch", "get me", "hand me", "拿", "递", "取", "带来", "送来"))
                Pick("bring");
            if (Has(text, "visit", "go to", "lead me", "take me to", "walk to", "head to", "去门", "到门",
                "去出口", "去一下", "带我去") && !Pick("visit")) return "";
            if (Has(text, "open", "打开", "开门") && !Pick("open")) return "";
            if (Has(text, "light", "start a fire", "start the fire", "get a fire going", "生火", "点火",
                "点燃", "点炉", "点着", "烧火", "把炉子点") && !Pick("light")) return "";
            foreach (var item in context.Items)
                foreach (var action in item.Verbs)
                    if (Affordances.Contains(text, action) && !Pick(action)) return "";
            return verb;
        }

        static ObservedItem DistanceChoice(ObservedItem[] options, TurnContext context, bool player, bool far)
        {
            if (!player) return SideDialogue.Pick(options, far);
            var distances = context.PlayerDistances;
            if (options.Any(i => !distances.ContainsKey(i.Id))) return null;
            var order = options.OrderBy(i => far ? -distances[i.Id] : distances[i.Id]).ToArray();
            return order.Length > 1 && Math.Abs(distances[order[0].Id] - distances[order[1].Id]) <= 0.01f
                ? null : order[0];
        }

        static bool Named(ObservedItem item, string clause) => Has(clause, item.Id, item.Label) ||
            item.Names.Any(term => Affordances.Contains(clause, term));

        ScopedTurn Resolve(string input, string clause, ObservedItem[] options, bool task, DialogueTurn aside)
        {
            if (Has(clause, "not", "never", "except", "neither", "不是", "不要", "别拿", "不选", "不去", "不拿"))
                return Reply("clarify", "negative");
            bool player = Has(clause, "离我", "靠我", "我身边", "我这边", "我旁边", "我手边",
                "closest to me", "closer to me", "nearest to me", "next to me", "from me", "by me",
                "near me", "my side", "for me to reach");
            bool actor = Has(clause, "离你", "靠你", "你那边", "你身边", "你旁边", "你手边", "你跟前",
                "closest to you", "closer to you", "nearest to you", "next to you", "from you", "near you",
                "by you", "your side", "for you to reach");
            bool near = Has(clause, "近", "手边", "跟前", "身边", "旁边", "靠你", "靠我", "closest",
                "closer", "nearest", "near", "nearer", "by me", "by you", "next to");
            bool far = Has(clause, "远", "far", "farthest", "furthest", "farther", "further");
            bool effort = Has(clause, "顺手", "省事", "省力", "少走", "好拿", "够得", "好够", "方便",
                "最容易", "轻松", "easiest", "easier", "less walking", "fewest steps", "least effort",
                "fewer steps", "shortest walk", "handy", "easy to reach", "arm's reach");
            bool explicitActor = actor || Has(clause, "你", "your", "you", "yourself");
            bool relative = actor || player || near || far || effort;
            // A common noun can match many items. Only a unique alias narrows that set.
            var named = options.Where(i => Named(i, clause)).ToArray();
            if (task &&
                named.Length == 1 && !relative && !MatchesArgument(named[0], receipt.Verb, clause))
                return Reply("clarify", "outside_offer");
            if (named.Length == 1 && !relative) return Choose(named[0].Id, "named");
            if (named.Length > 1 && !relative) return Reply("clarify", "multiple");
            if (relative)
            {
                if (actor && player || near && far || (far && effort) || (effort && player && explicitActor) ||
                    Has(clause, "if convenient", "if it's convenient", "when convenient", "方便的话", "有空"))
                    return Reply("clarify", "conflicting_reference");
                if (effort && !actor && !player &&
                    (policy == TurnPolicy.Standard || !explicitActor && (reviewer == null ||
                     !Has(clause, "拿", "递", "取", "bring", "grab", "pick", "get", "reach"))))
                    return Reply("clarify", "unclear_actor");
                if (!effort && (!actor && !player || !near && !far))
                    return Reply("clarify", "unclear_origin");
                var pool = named.Length > 1 ? named : options;
                var best = DistanceChoice(pool, snapshot, player, far);
                if (best == null || named.Length == 1 && named[0].Id != best.Id)
                    return Reply("clarify", "uncertain_distance");
                if (effort && !player && policy == TurnPolicy.Scoped)
                    return Review(input, pool, best.Id);
                return Choose(best.Id, "distance");
            }
            // An unavailable named object must not silently become the only remaining pickup.
            if (task && options.Length == 1 && receipt.Verb != "bring" &&
                PlainTask(clause).Equals(receipt.Verb, StringComparison.OrdinalIgnoreCase))
                return Choose(options[0].Id, "authorized_task");
            if (task || Has(clause, "那把", "那个", "这个", "这把", "that one", "this one", "which", "哪", "还是"))
                return Reply("clarify", "ambiguous");
            return Reply("aside", aside?.Source ?? "unknown", aside);
        }

        public bool Confirm(ScopedTurn ticket, TurnContext context, long tick, Func<Interaction, string> check)
        {
            Guard();
            if (ticket == null || ticket != Current || !ticket.CanConfirm) return false;
            if (!Live(context, tick)) { Stale(); return false; }
            ticket.CanConfirm = false;
            inCallback = true;
            try { return ledger.Confirm(receipt, check); }
            finally { inCallback = false; Synchronize(ticket); }
        }

        public bool Settle(ScopedTurn ticket, TurnContext context, long tick, Func<Interaction, string> check,
            Func<Interaction, bool> applyAndVerify)
        {
            Guard();
            if (ticket == null || ticket != Current || ticket.Route != "running") return false;
            if (!Live(context, tick)) { Stale(); return false; }
            inCallback = true;
            try { return ledger.Settle(receipt, check, applyAndVerify); }
            finally { inCallback = false; Synchronize(ticket); }
        }

        void Synchronize(ScopedTurn ticket)
        {
            ticket.Route = receipt.State;
            ticket.Reason = receipt.Reason ?? receipt.State;
            if (receipt.State != "running") Release();
        }
    }
}
