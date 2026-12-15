using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using static LSM.GameAI.RoleData;

namespace LSM.GameAI
{
    public sealed partial class ScopedTurns
    {
        // Preserve the host's subset across a switch to a different verb. Never
        // carry the old preview, claim, or token forward into a replacement offer.
        string offerVerb;
        IReadOnlyList<string> offerIds;

        /// <summary>Optional at a loading screen. Initializes the fixed rule set without touching a scene or a session.</summary>
        public static void WarmupGrounded()
        {
            string text = GroundedLine.Clean("hello");
            _ = Parts(text);
            _ = Hit("stop_word", text);
            _ = Hint(text, out _);
        }

        ObservedItem[] Allowed(TurnContext context, string verb) => context.Items.Where(item =>
            item.Verbs.Contains(verb) && (offerVerb != verb || offerIds.Contains(item.Id))).ToArray();

        ScopedTurn AskGrounded(string input, TurnContext context, long tick)
        {
            bool running = receipt?.State == "running";
            if (receipt?.State == "preview")
            {
                string verb = offerVerb ?? receipt.Verb;
                var ids = offerIds ?? receipt.Options;
                if (!Offer(context, tick, verb, ids.ToArray())) return Stale();
            }
            if (!Rules.PlainLine(input, 256))
            {
                if (running) Release();
                return Reply("clarify", "invalid_input");
            }
            GroundedDecision plan;
            try
            {
                string text = GroundedLine.Clean(input);
                if (running)
                {
                    // Live interruption does not consult the model, wait for a
                    // provider or start another action.
                    bool stop = GroundedLine.Interrupt(text);
                    if (!stop && GroundedLine.Continues(text)) return Current;
                    if (!stop)
                    {
                        var signal = new GroundedLine(text, context, Allowed(context, "bring"), false);
                        stop = signal.Classify().Route == "cancel";
                    }
                    // Uncertain input drops authority too. Do not count it as
                    // a recognized withdrawal in telemetry or replay.
                    Release();
                    return stop ? Reply("cancel", "withdrawn") : Reply("clarify", "interrupted");
                }
                plan = new GroundedLine(text, context, Allowed(context, "bring"), receipt?.Verb == "bring").Classify();
            }
            catch (Exception ex) when (ex is RegexMatchTimeoutException || ex is TypeInitializationException ||
                                       ex is KeyNotFoundException)
            {
                if (running) Release();
                return Reply("clarify", ex is RegexMatchTimeoutException ? "policy_timeout" : "policy_unavailable");
            }
            if (plan.Route == "cancel") Release();
            if (plan.Route == "aside")
            {
                var answer = GroundedAnswer(input, context.Actor, plan.Fact);
                return Reply("aside", plan.Reason, answer);
            }
            if (plan.Route != "preview" && plan.Route != "review") return Reply(plan.Route, plan.Reason);
            var pool = Allowed(context, plan.Verb);
            if (!pool.Any(item => item.Id == plan.Id)) return Reply("clarify", "outside_offer");
            if (receipt?.Verb != plan.Verb && !Offer(context, tick, plan.Verb, pool.Select(i => i.Id).ToArray()))
                return Reply("clarify", "unavailable");
            if (!receipt.Options.Contains(plan.Id)) return Reply("clarify", "outside_offer");
            if (plan.Route == "review")
                return reviewer == null ? Reply("clarify", "unavailable") : Review(input, pool, plan.Id);
            return Choose(plan.Id, plan.Reason);
        }

        DialogueTurn GroundedAnswer(string input, string actor, string fact)
        {
            if (dialogue == null) return null;
            var answer = dialogue.Turn(input, actor, false, fact == "" ? "offline" : "rank");
            if (answer.Source == "pending") return dialogue.Complete(answer, fact);
            if (fact == "" || answer.Fact != "" || answer.Source == "ambiguous") return answer;
            // Only a host-authored answer can assert a local fact. A recognized
            // paraphrase can use a canonical question if that catalog contains it.
            string key = fact == "hello" ? "hi" : fact == "joke" ? "tell me a joke" :
                fact == "breakfast" ? "what's for breakfast" : "will it rain tomorrow";
            var canonical = dialogue.Turn(key, actor, false);
            return canonical.Fact == fact ? canonical : answer;
        }

        readonly struct GroundedDecision
        {
            internal readonly string Route, Reason, Id, Verb, Fact;
            internal GroundedDecision(string route, string reason, string id = "", string verb = "", string fact = "")
            {
                Route = route;
                Reason = reason;
                Id = id;
                Verb = verb;
                Fact = fact;
            }
        }

        // Pure interpretation. The output carries no receipt and has no effect
        // until the session validates it against the host's current offer.
        sealed class GroundedLine
        {
            readonly string text, focus;
            readonly string[] parts;
            readonly TurnContext context;
            readonly ObservedItem[] targets, named;
            readonly bool choosing;
            readonly Dictionary<(string signal, string phrase), bool> signals =
                new Dictionary<(string, string), bool>();
            static readonly Regex Whitespace = new Regex(@"\s+", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));

            // Scope this cache to one input, including its clauses. A repeated
            // phrase on a later frame is always resolved against the new room.
            bool Hit(string signal, string phrase)
            {
                var key = (signal, phrase);
                if (!signals.TryGetValue(key, out bool result)) signals[key] = result = RoleData.Hit(signal, phrase);
                return result;
            }

            internal static string Clean(string input) => Whitespace.Replace(input.Trim().ToLowerInvariant()
                .Replace('’', '\'').Replace('‘', '\'').Replace("dont ", "don't ").Replace("cant ", "can't ")
                .Replace("i'ma ", "i will ").Replace("plz", "please").Replace("i ll ", "i'll "), " ");

            internal static bool Interrupt(string s)
            {
                if (NegatedStop(s)) return false;
                bool quoted = RoleData.Hit("quoted", s) || RoleData.Hit("quote", s);
                if (OuterStop(s, quoted) >= 0 || CancelsQuote(s) ||
                    OwnWords(s) && RoleData.Hit("clear_end", s)) return true;
                if (quoted) return false;
                if (RoleData.Hit("clear_end", s) && (OwnWords(s) || !History(s))) return true;
                if (RoleData.Hit("memory", s) || RoleData.Hit("report", s) || RoleData.Hit("guarded", s)) return false;
                if (RoleData.Hit("new_abort", s)) return true;
                if (RoleData.Hit("hard", s) || RoleData.Hit("stop_word", s) || RoleData.Hit("prohibited", s)) return true;
                return !RoleData.Hit("temporary", s) && (RoleData.Hit("withdraw", s) || RoleData.Hit("explicit_cancel", s) ||
                    RoleData.Hit("retire", s) || RoleData.Hit("no_action", s) && (RoleData.Hit("warm", s) || RoleData.Hit("exit", s)));
            }

            internal static bool Continues(string s)
            {
                // A clear report or a negated stop does not itself supersede
                // motion. A new independent clause must be handled separately.
                if (Parts(s).Length != 1) return false;
                return NegatedStop(s) || (RoleData.Hit("quoted", s) && RoleData.Hit("report", s));
            }

            static bool NegatedStop(string s) => Has(s, "不要取消", "不要撤", "别取消", "别撤", "别停", "不用停", "别说停",
                "don't cancel", "do not cancel", "don't stop", "do not stop", "don't forget", "do not forget");
            static bool History(string s) => Has(s, "yesterday", "years ago", "last night", "i remember", "when i", "last year",
                "i said", "i told", "昨天", "我以前", "上次我", "那时", "还记得", "记得我", "以前我", "去年", "那会儿");
            static bool OwnWords(string s) => Has(s, "当没", "当我没", "当咱没", "what i said", "what i asked", "i asked you", "i told you");
            static bool CancelsQuote(string s) => Has(s, "cancel \"", "cancel '", "cancel “", "撤销“", "撤回“", "取消“", "”取消", "”撤回", "”撤销");
            static int OuterStop(string s, bool quoted)
            {
                int start = Last("explicit_stop", s);
                if (start < 0) return -1;
                // A stop after the closing quotation is a live instruction.
                // A stop inside the quote has no authority over a running job.
                if (quoted && (!RoleData.Hit("quote", s) || RoleData.Hit("quote", s.Substring(start)))) return -1;
                return start;
            }
            static bool Accompany(string s) => Has(s, "带我去", "领我去", "陪我去", "送我去", "帮我去", "替我去",
                "领我走", "陪我走", "带我走", "带我出门", "领我出门", "帮我生火", "帮我点火", "帮我点燃");

            internal GroundedLine(string input, TurnContext view, ObservedItem[] options, bool waiting)
            {
                text = input;
                context = view;
                targets = options;
                choosing = waiting;
                named = Mentions(input);
                parts = Parts(input);
                focus = Focus();
            }

            ObservedItem[] Mentions(string s) => targets.Where(i => Named(i, s)).ToArray();

            static GroundedDecision Ask(string reason) => new GroundedDecision("clarify", reason);
            static GroundedDecision Stop(string reason) => new GroundedDecision("cancel", reason);
            static GroundedDecision Ignore(string reason) => new GroundedDecision("none", reason);
            static GroundedDecision Talk(string reason, string fact = "") => new GroundedDecision("aside", reason, fact: fact);
            static GroundedDecision Pick(string id, string reason, string verb = "bring") =>
                new GroundedDecision("preview", reason, id, verb);

            bool Relative(string s) => Hit("near", s) || Hit("far", s) || Hit("effort", s) ||
                Hit("left", s) || Hit("right", s);

            string Focus()
            {
                if (parts.Length < 2) return text;
                for (int i = parts.Length - 1; i >= 0; i--)
                {
                    string p = parts[i];
                    if (Hit("retire", p) || Hit("hard", p) || Hit("stop_word", p)) return p;
                    if (p.Length <= 12 && Has(p, "请", "谢谢", "多谢", "麻烦了", "please", "thank you", "thanks", "mei", "小梅",
                        "would you", "could you", "will you", "行不行", "好不好", "行吗", "okay") &&
                        !Hit("exit", p) && !Hit("warm", p) && Mentions(p).Length == 0) continue;
                    if (Hit("exit_request", p) || Hit("warm", p) || Relative(p) || Mentions(p).Length != 0) return p;
                }
                return text;
            }

            string Topic(string s, bool requested, string intent)
            {
                if (Hit("joke", s) && !Has(s, "不开玩笑", "别开", "别讲", "不想听", "don't tell", "no joke", "not a joke", "funny how", "funny i"))
                    return "joke";
                if (Hit("breakfast", s))
                    return Has(s, "today", "今天", "今早", "昨天", "昨晚", "yesterday", "last week", "this morning",
                        "后天", "过敏", "allergic", "多少钱", "几点", "how much", "calories", "what time") ? "" : "breakfast";
                if (Hit("weather", s) && (Hit("question", s) || intent == "aside" || Has(s, "forecast", "天气", "预报", "雨")) &&
                    !Has(s, "伞", "umbrella", "raincoat", "will you bring", "yesterday", "temperature", "气温", "昨天", "上周", "去年", "打雷", "暴雪", "漏雨", "修理"))
                    return "forecast";
                if (!requested && Hit("hello", s) && s.Length < 65 && !Has(s, "which", "what time", "what is", "what's that",
                    "who", "where", "when", "can you", "could you", "give", "help", "多少钱", "怎么走", "能不能", "有没有", "我想", "我要", "谁", "哪", "什么"))
                    return "hello";
                return "";
            }

            GroundedDecision TaskFor(string s)
            {
                bool move = Hit("move", s);
                var actions = context.Items.Where(i => i.Verbs.Contains("visit") || i.Verbs.Contains("light")).ToArray();
                var mentioned = actions.Where(i => Named(i, s)).ToArray();
                bool leave = Hit("exit_request", s) && !Has(s, "let's go with", "let's go for", "out of the two",
                    "something out of", "on my way", "on our way", "before we go", "when i go",
                    "when we go", "got lost", "my way out") || mentioned.Any(i => i.Verbs.Contains("visit") &&
                    (move || Has(s, "visit")) && !Has(s, "on my way", "way out", "left", "got lost", "找出", "帮我找", "传送门", "去过"));
                bool kindle = Hit("warm", s) && Hit("ignite_request", s);
                if (kindle && Has(s, "拿点", "来点", "取点", "要点", "给点", "递点", "借点", "买点") &&
                    Has(s, "柴", "木炭", "火种", "木头")) return Ask("unsupported_verb");
                if (!leave && !kindle) return default;
                if (Hit("no_action", s)) return Stop("task_withdrawn");
                if (!Hit("direct_task", s)) return Ignore("not_addressed");
                if (leave && kindle || mentioned.Length > 1) return Ask("two_tasks");
                if (Hit("real_question", s) || Has(s, "would it", "what if", "do i", "plan to", "i'll go",
                    "i'm going", "i'll be", "i'm heading", "i'm leaving", "myself", "i can", "i'll light", "i will light",
                    "is warm", "is burning", "is lit", "i know how", "away from", "back from", "我自己", "我要去",
                    "我打算", "我准备", "我来点", "我要出", "自己生火", "自己点", "我会生", "我会点", "我想去", "我会去", "远离",
                    "离开门", "别靠近", "不要靠近", "的话", "我先去", "我来生", "自己出门", "我要走了") ||
                    Has(s, "我去", "我走") && !Accompany(s))
                    return Ignore("description");
                string verb = leave ? "visit" : "light";
                var available = (mentioned.Length == 0 ? actions : mentioned).Where(i => i.Verbs.Contains(verb)).ToArray();
                return available.Length == 1 ? Pick(available[0].Id, "live_verb", verb) : Ask("unavailable");
            }

            GroundedDecision Relation(string s)
            {
                bool left = Hit("left", s) && !Has(s, "i left", "left behind", "have left", "left it", "left over");
                bool right = Hit("right", s);
                if (left && right)
                {
                    if (!Has(s, "first", "第一", "头一", "头一个") || !Has(s, "from", "从", "数")) return Ask("two_sides");
                    left = Has(s, "从左", "from the left", "from left");
                    right = !left;
                }
                if (Has(s, "right there", "that's right", "that one there", "that one i", "that one i'm",
                    "指向", "我指", "我说的那个", "how to reach") && !Has(s, "closest", "nearest", "beside", "脚边", "旁边"))
                    return Ask("no_pointing");
                bool near = Hit("near", s);
                bool far = Hit("far", s) && !Has(s, "不想走远", "别走远", "不用走远", "不用跑远", "不必走远", "别跑远",
                    "don't go far", "don't walk far", "not far", "how far", "too far", "as far", "别走太远");
                bool effort = Hit("effort", s);
                bool player = Hit("player", s) || Has(s, "and to me", "and me", "和我", "跟我");
                bool actor = Hit("actor_position", s) || Has(s, "and to you", "and you", "和你", "你边上", "小梅那", "你身边", "你在的地方");
                if (actor && Has(s, "往我这", "向我这", "替我", "给我拿", "送到我这") && !Has(s, "离我", "靠我", "挨着我"))
                    player = false;
                bool side = left || right;
                if (!(side || near || far || effort)) return default;
                if (targets.Length < 2) return Ask("tied_or_missing");
                ObservedItem best;
                if (side)
                {
                    var x = context.Horizontal;
                    if (targets.Any(i => !x.ContainsKey(i.Id))) return Ask("tied_or_missing");
                    var order = targets.OrderBy(i => right ? -x[i.Id] : x[i.Id]).ToArray();
                    if (Math.Abs(x[order[0].Id] - x[order[1].Id]) <= 0.01f) return Ask("tied_or_missing");
                    best = order[0];
                }
                else
                {
                    if (far && Has(s, "不用走", "不要走", "少走", "别走", "不用你", "不用跑", "省得你", "省得我", "省得走", "别跑远",
                        "can't walk", "don't walk", "don't have to walk"))
                        far = false;
                    else if (far && Has(s, "from my", "from your", "from where", "from you", "from me", "less close",
                        "离我", "离你", "离小梅", "我这边", "你那边", "more of a walk", "my end", "your end")) near = false;
                    if (player && actor || near && far) return Ask("conflicting_reference");
                    if (effort && !near && !context.EffortByDistance) return Ask("route_blocked");
                    if (!effort && !player && !actor && !Hit("actor", s)) return Ask("missing_origin");
                    best = DistanceChoice(targets, context, player, far);
                    if (best == null) return Ask("tied_or_missing");
                }
                if (effort && !near && !far && !side && !actor && !player && !Hit("actor", s) &&
                    !Has(s, "取", "拿", "给", "伸手", "省力", "递", "靠", "挑", "选", "步", "receive", "pass", "bring",
                        "hand", "get", "pick", "take", "give", "fetch", "grab", "reach", "walk", "steps", "for you", "effort"))
                    return new GroundedDecision("review", "indirect", best.Id, "bring");
                return Pick(best.Id, "live_relation");
            }

            GroundedDecision Alternate(string id, string reason)
            {
                if (targets.Length != 2 || !targets.Any(i => i.Id == id)) return Ask("no_alternative");
                return Pick(targets.First(i => i.Id != id).Id, reason);
            }

            GroundedDecision Contrast(bool repair)
            {
                if (Has(text, "or", "either", "both", "或者", "还是说", "以及", "都要", "都拿", "都给", "一起给"))
                    return Ask("multiple_options");
                foreach (var word in new[] { "rather than", "instead of", " over the ", "而不是", "也不选" })
                {
                    int pos = text.IndexOf(word, StringComparison.Ordinal);
                    if (pos <= 0) continue;
                    string prefix = text.Substring(0, pos);
                    var kept = Mentions(prefix);
                    if (kept.Length == 1 && !Hit("neg_ref", prefix)) return Pick(kept[0].Id, "preferred");
                }
                var yes = new HashSet<string>();
                var no = new HashSet<string>();
                string lastPositive = "", lastNamed = "";
                foreach (string part in parts)
                {
                    var ids = Mentions(part);
                    if (ids.Length != 1) continue;
                    lastNamed = ids[0].Id;
                    if (Hit("neg_ref", part) && !Has(part, "不对", "你不用", "not the one i meant", "不用管", "no wait", "no i", "不行不行"))
                    {
                        no.Add(lastNamed);
                        continue;
                    }
                    yes.Add(lastNamed);
                    if (Hit("later_choice", part) || Has(part, "才对", "才是", "就它", "改", "i'm going", "i'm choosing",
                        "i'm here for", "will do")) lastPositive = lastNamed;
                }
                if (no.Count == named.Length && yes.Count == 0 ||
                    parts.Length == 1 && (Hit("retire", text) || Hit("withdraw", text)) &&
                    Has(text, "和", "以及", "都", "and", "or", "nor", "either"))
                    return Stop("withdrawal");
                if (yes.Count == 1 && no.Count == 1 && !no.Overlaps(yes)) return Pick(yes.First(), "contrast");
                if (lastPositive != "" && lastPositive == lastNamed && !no.Contains(lastPositive) &&
                    (repair || no.Count != 0 || yes.Count > 1)) return Pick(lastPositive, "corrected_choice");
                if (lastNamed != "" && repair && !no.Contains(lastNamed)) return Pick(lastNamed, "revised_choice");
                if (repair || Hit("neg_ref", text))
                {
                    foreach (string marker in new[] { "correction", "later_choice", "neg_ref" })
                    {
                        int start = Last(marker, text);
                        if (start < 1) continue;
                        var head = Mentions(text.Substring(0, start));
                        var tail = Mentions(text.Substring(start));
                        if (head.Length != 1 || tail.Length != 1 || head[0].Id == tail[0].Id) continue;
                        if (marker == "neg_ref" && !Hit("neg_ref", text.Substring(0, start)) &&
                            !no.Contains(head[0].Id)) return Pick(head[0].Id, "positive_span");
                        if (!Hit("neg_ref", text.Substring(start)) && !no.Contains(tail[0].Id))
                            return Pick(tail[0].Id, "repaired_span");
                    }
                }
                return Ask("multiple_options");
            }

            GroundedDecision Resolve(bool repair, bool pull)
            {
                var plan = ResolveChoice(repair, pull);
                if (plan.Route != "preview" && plan.Route != "review") return plan;
                // An alias and a position can name the same item. Never allow a
                // later spatial phrase to accidentally re-select an excluded ID.
                foreach (string clause in parts)
                {
                    if (!Hit("neg_ref", clause) || Hit("temporary", clause) ||
                        Has(clause, "不对", "不用管", "no wait", "no i", "not only")) continue;
                    var excluded = Mentions(clause);
                    if (excluded.Length == 1 && excluded[0].Id == plan.Id) return Ask("excluded");
                    if (excluded.Length == 0 && Relative(clause))
                    {
                        var rejected = Relation(clause);
                        if (rejected.Id == plan.Id || rejected.Route == "clarify") return Ask("excluded");
                    }
                }
                return plan;
            }

            GroundedDecision ResolveChoice(bool repair, bool pull)
            {
                var fresh = Mentions(focus);
                bool denied = Hit("neg_ref", text);
                bool alternative = Hit("only_except", text) || Hit("other", text) && denied;
                if (named.Length > 1) return Contrast(repair);
                if (named.Length == 1 && alternative) return Alternate(named[0].Id, "exclude_one");
                bool recent = (repair || denied || pull || Hit("later_choice", focus)) && focus != text &&
                    (fresh.Length != 0 || Relative(focus));
                if (recent && Relative(focus) && !(Hit("actor", focus) || Hit("player", focus) ||
                    Hit("left", focus) || Hit("right", focus) || Hit("effort", focus))) recent = false;
                string part = recent ? focus : text;
                bool negative = Hit("neg_ref", part) && !Hit("temporary", part) &&
                    !Has(part, "不对", "no wait", "no i", "no,", "not only", "不想让你", "别特地", "不用你", "别累",
                        "别来回", "别跑", "别多走", "不用管", "别绕", "without moving", "别走太远", "不要走太远");
                var reference = Relation(part);
                if (alternative && reference.Route == "preview") return Alternate(reference.Id, "exclude_side");
                if (negative && (named.Length != 0 || reference.Route != null))
                    return pull ? Stop("excluded") : Ask("excluded");
                if (pull && !(recent || Hit("temporary", text) ||
                    Has(text, "no rush", "i'm good with", "don't mind", "don't care", "我都行", "我无所谓")))
                    return Stop("withdrawal");
                if (reference.Route != null && (named.Length == 0 || part != text && fresh.Length == 0)) return reference;
                if (named.Length == 1)
                {
                    if (reference.Route == "preview" && named[0].Id != reference.Id) return Ask("conflicting_reference");
                    return Pick(named[0].Id, "live_name");
                }
                return pull ? Stop("withdrawal") : default;
            }

            static readonly Regex ChoiceWords = new Regex(
                @"[\s\p{P}]+|\b(?:i|we|me|mei|please|thank|thanks|you|it|that|the|this|one|umbrella|brolly|color|colour|colored|coloured|a|an|in|just|only|yes|ok|okay|right|let|let's|us|my|choice|is|for|of|on|go|with|bring|give|pick|get|fetch|hand|grab|take|pass|borrow|lend|want|need|choose|prefer|like|i'd|i'll|will|would|could|can|mind|have|make|select|to|how|about|maybe|then|sure|fine|do|good|works|best|sounds|great)\b|" +
                @"小梅|麻烦|谢谢|劳驾|拜托|可以|能不能|怎么样|给我|这回|这次|好的|就要|帮忙|行吗|行不行|没错|可否|帮个忙|[嗯好啊哈欸那这把个支只件淡深浅色的我就先拿来带用借给递选挑想要请帮你替咱送过取伞雨一吧呀啦哦嘛呢成行了能吗]",
                RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40));

            // A lone color can answer an active offer. Strip only actual aliases
            // and the grammar of a short answer. Unknown nouns don't become items.
            bool ChoiceFragment()
            {
                string rest = text;
                foreach (var item in named)
                {
                    rest = rest.Replace(item.Label.ToLowerInvariant(), "").Replace(item.Id.ToLowerInvariant(), "");
                    foreach (var alias in item.Names) rest = rest.Replace(alias.ToLowerInvariant(), "");
                }
                return ChoiceWords.Replace(rest, "").Length == 0;
            }

            internal GroundedDecision Classify()
            {
                string s = text;
                if (parts.Length == 0) return Ask("no_reference");
                bool spoken = Hit("report", s), past = Hit("memory", s);
                bool quoted = Hit("quoted", s) || Hit("quote", s);
                bool repair = Hit("correction", s) || Hit("repair", s);
                bool fresh = Hit("later_choice", focus) || Hit("new_task", focus);
                bool asked = Hit("request", s), selected = Relative(s);
                bool denied = Hit("neg_ref", s), retraction = Hit("retire", s);
                bool cancel = Has(s, "当我没", "当没", "取消", "撤回", "撤了", "撤销", "打消", "收回", "disregard", "undo",
                    "cancel", "never mind", "withdraw", "take back", "end this", "作罢", "作废", "scratch", "forget", "drop that");
                bool physical = Hit("temporary", s) && selected &&
                    !Has(s, "别动", "别继续", "别拿", "别帮我拿", "不要啦", "都不要", "别走了", "不用了", "再方便", "也不用",
                        "我有伞", "either umbrella", "i won't", "won't be", "leave them", "neither", "no thanks", "no thank you");
                bool newTask = Hit("exit_request", focus) || Hit("warm", focus) && Hit("ignite", focus);
                bool active = newTask || Mentions(focus).Length > 0 || Relative(focus);
                bool replace = focus != s && s.LastIndexOf(focus, StringComparison.Ordinal) > 0 && active &&
                    !Hit("retire", focus) && !Hit("neg_ref", focus) && !Hit("no_action", focus) &&
                    (fresh || newTask || repair || denied || cancel);
                string last = parts[parts.Length - 1];
                bool finalNo = Hit("retire", last) || Hit("hard", last) || Hit("stop_word", last);
                bool pairing = Hit("only_except", s) || Hit("other", s) && (denied || named.Length != 0);
                bool history = History(s);
                bool withdraw = !(physical || replace || pairing || named.Length > 1 && !finalNo);

                if (NegatedStop(s)) return Ignore("negated_stop");
                bool newOrder = replace && (fresh || newTask || repair) && !Hit("guarded", focus) &&
                    !Hit("description", focus) && !Hit("memory", focus) && !Hit("report", focus) &&
                    !Has(focus, "i already have", "i have", "i've got", "i own", "我有", "我找到", "自己有", "自己带");
                int outer = OuterStop(s, quoted);
                if (outer >= 0 && !(newOrder && s.LastIndexOf(focus, StringComparison.Ordinal) > outer))
                    return Stop("explicit_stop");
                if (Hit("new_abort", s) && !(newOrder || quoted || history || pairing && !denied)) return Stop("withdrawal");
                if (quoted && (CancelsQuote(s) || OwnWords(s) && Hit("clear_end", s))) return Stop("quoted_request");
                if (quoted) return Ignore("reported");
                int clearEnd = Last("clear_end", s);
                if (clearEnd >= 0 && (!history || OwnWords(s)) &&
                    !(newOrder && s.LastIndexOf(focus, StringComparison.Ordinal) > clearEnd)) return Stop("declined_offer");
                if (Hit("stop_word", s) || cancel && withdraw && !history &&
                    !Has(s, "不要取消", "别取消", "不要撤", "don't cancel", "do not cancel", "取消了吗", "did i", "did you"))
                    return Stop("withdrawal");
                if (Hit("countermand", s) && !(cancel && replace))
                    return spoken || past ? Ignore("negated_change") : Stop("negated_change");
                string hint = Hint(s, out int margin);
                string intent = margin >= 120 ? hint : "";
                string confident = margin >= 320 ? hint : "";
                string topic = Topic(s, named.Length != 0, intent);
                if (topic == "" && Hit("breakfast", s) && !Hit("warm", s) && !Hit("exit_request", s))
                    return Talk("no_authored_fact");
                if (topic == "forecast" && !retraction && !Hit("new_task", s) && Has(s, "stop raining", "rain stop",
                    "rain stops", "雨停", "雨会停", "雨什么时候停", "雨啥时候停", "天气预报")) return Talk("topic", topic);
                if (!history && finalNo && parts.Length > 1 && !(Hit("quoted", last) || Hit("report", last) ||
                    Hit("memory", last) || physical || pairing || named.Length > 1 && Mentions(last).Length > 0))
                    return Stop("final_withdrawal");
                if (Hit("hard", s) && !history && !spoken && !(Hit("conditional", parts[0]) && !Hit("hard", parts[0])) &&
                    !Has(s, "did you", "说", "i asked", "停雨")) return Stop("stop");
                bool timeShift = Hit("time_shift", s);
                bool withdrawn = Hit("withdraw", s);
                if (withdraw && !history && (retraction || cancel || confident == "cancel" && withdrawn) &&
                    (!(spoken || past) || cancel || intent == "cancel" ||
                        Hit("retire", focus) && !(Hit("memory", focus) || Hit("report", focus))))
                    return Stop("withdrawal");

                bool pull = withdrawn && !(physical || replace || pairing);
                if (topic != "" && !(past && topic == "joke" || Hit("warm", s) && Hit("ignite", s) ||
                    Hit("exit_request", s) && Hit("new_task", s)) &&
                    !(topic == "hello" && (pull || asked && !Has(s, "招呼", "hello", "hi", "好久", "你好", "long time", "how are"))))
                    return Talk("topic", topic);

                bool query = Hit("question", s);
                if (Has(s, "what if", "did you say", "哪一把", "哪一个", "我刚才说的", "刚才说的那", "我说的那个", "刚才那一") &&
                    (named.Length > 1 || Hit("deixis", s) && named.Length == 0 && !selected)) return Ask("missing_reference");
                if (Hit("prohibited", s)) return spoken || past ? Ignore("prohibited") : Stop("prohibited");
                bool deferredChoice = newTask && Has(parts[0], "i'll choose", "i'll pick", "i'll decide", "我再选", "我再挑") &&
                    !Hit("guarded", focus);
                if (Hit("guarded", s) && !deferredChoice)
                    return Hit("debate", s) || Hit("unclear", s) && (named.Length > 1 ||
                        Has(s, "whichever", "whatever", "哪把")) ? Ask("condition") : Ignore("conditional");
                if (Hit("speaker_guard", s) && !(newOrder && repair && !Hit("speaker_guard", focus)))
                    return Ignore("subject_or_intent");
                if (Hit("observer", s) && !Accompany(s) && !((timeShift || repair || newOrder) && fresh && !Hit("observer", focus)))
                    return Ignore("observer");
                bool corrected = !history && Hit("correction", s) &&
                    Has(s, "应该是", "我说错", "说错了", "说反了", "口误", "看错", "i meant", "i mean", "my mistake", "typo", "misspoke");
                if ((spoken || past) && !corrected && !((timeShift || newOrder && cancel || selected && asked && Has(s, "看过去", "从你那", "from where you stand")) && focus != s && !Hit("memory", focus) && !Hit("report", focus)))
                {
                    if (Hit("deixis", s) && Has(s, "我想借", "我想拿", "给我带", "我要借", "帮我挑", "我指的", "我说的那",
                        "我刚想说", "i'd like", "i've been pointing", "i was talking about", "can i get", "i'll borrow"))
                        return Ask("missing_reference");
                    if (!spoken && !history && query && named.Length == 0 && !selected && !Hit("warm", s) && !Hit("exit_request", s))
                        return Talk("unrelated");
                    return Ignore("reported");
                }
                if (Hit("information_only", s) && !(replace && fresh && !Hit("information_only", focus)))
                {
                    if (Hit("unclear", s) && named.Length > 1) return Ask("question");
                    return named.Length != 0 || selected ? Ignore("information") : Talk("information");
                }
                if (Hit("unsupported", s)) return Ask("unsupported_verb");
                bool undecided = Hit("debate", s) && !(pairing || repair && !query ||
                    Has(s, "两把都能", "都行", "whatever works", "either way", "if both", "or not", "between me",
                        "between you", "if either", "either side"));
                if (undecided || Has(s, "我还没想好", "没有想好", "我没想好", "i can't decide", "i haven't decided", "哪把都可以",
                    "都给我", "both of them please")) return Ask("ambiguous");
                if (Hit("conditional", s) && !(Has(s, "if possible", "if you can", "if you don't mind", "if you please",
                    "if both", "if it's", "if that's", "if convenient", "even if", "如果可以", "要是能", "要是两", "要是都",
                    "要是可以", "如果两", "如果都", "如果方便", "要是方便") ||
                    replace && (selected || newTask || Hit("new_task", focus)) || repair && named.Length > 1))
                    return Hit("unclear", s) && asked && named.Length == 0 ? Ask("condition") : Ignore("conditional");
                if (Has(s, "can you see", "can i see", "could you see", "do you see", "can you tell", "do you think",
                    "do you remember", "看得见", "看得到", "有没有看见", "是否", "能看到", "看见了"))
                    return named.Length != 0 || selected ? Ignore("question") : Talk("question");

                var task = TaskFor(focus);
                if (task.Route == null && focus != s && !selected && !(fresh && named.Length != 0)) task = TaskFor(s);
                if (task.Route != null)
                {
                    if (named.Length != 0 && Has(s, "and", "then", "然后", "接着", "同时", "再去") &&
                        !Hit("correction", s) && !denied) return Ask("two_tasks");
                    if (named.Length != 0 && !(replace || repair || pull || Has(s, "先", "instead", "rather")))
                        return Ask("two_tasks");
                    if (Hit("warm", s) && Hit("ignite", s) && Hit("exit_request", s) && !Hit("correction", s) &&
                        !Has(s, "不去", "懒得", "不想", "不要去", "instead", "forget", "rather than"))
                        return Ask("two_tasks");
                    return task;
                }
                if (pull && !(replace || selected || named.Length != 0 || pairing || physical) ||
                    intent == "cancel" && !(asked || selected || query || named.Length != 0)) return Stop("withdrawal");
                if (Hit("real_question", s) && !Has(s, "bring", "hand", "give", "take", "go with", "get me",
                    "pass me", "could i have", "借我", "帮我", "给我", "我要", "我想", "就要", "拿", "选", "递", "取",
                    "i want", "i'll", "i need"))
                {
                    if (Hit("unclear", s) && (Has(s, "which", "哪", "选", "决定", "one with") || named.Length > 1))
                        return Ask("question");
                    return named.Length != 0 || selected ? Ignore("question") : Talk("question");
                }
                if (Hit("info", s) && (!(asked || repair || pull || Has(s, "吧", "就", "please", "for me", "thanks")) ||
                    Has(s, "i like", "i love", "我喜欢") && !Hit("later_choice", s)))
                    return named.Length != 0 ? Ignore("mention") : Talk("mention");
                if ((named.Length != 0 || selected) && Hit("not_selection", s) && !(pairing || repair ||
                    newOrder && !Hit("not_selection", focus) || Has(s, "给我", "递给", "就拿", "我选", "i'd like", "i'll take", "i want")))
                    return Has(s, "指", "pointed", "showed", "third", "中间", "between")
                        ? Ask("unknown_reference") : Ignore("not_selection");
                if (named.Length == 1 && !denied && Hit("different_copy", s)) return Ask("unknown_copy");
                if (Hit("landmark", s) && !pairing) return Ask("unknown_reference");
                if (Hit("conflicting_verb", s) && !(pairing || newOrder && !Hit("conflicting_verb", focus)))
                    return Ask("unsupported_verb");
                if ((selected || named.Length != 0) && Hit("description", s) && !(pairing || newOrder ||
                    Has(s, "where i'm", "where you're", "whichever", "the one i'm", "one you're", "from my position",
                        "from where", "from here", "递我", "给我", "交给", "拿来", "拿它", "给我用", "pass it", "give it", "can i use", "i'll have")))
                    return Ignore("description");
                bool noun = Has(s, "伞", "umbrella", "umbrellas");
                if (context.Items.Any(i => i.Verbs.Contains("bring") && !targets.Contains(i) && Named(i, s)))
                    return Ask("outside_offer");
                if (!noun && (named.Length > 0 || selected) && Has(s, "灯", "箱", "钥匙", "车", "雨衣", "帽", "衣服", "鞋", "墙", "天空", "衬衫", "头发",
                    "lamp", "box", "key", "car", "coat", "bike", "hat", "shirt", "shoes", "sky", "wall", "jacket", "hair",
                    "dress", "raincoat", "skies") && (named.Length != 0 || !Hit("deixis", s))) return Ask("other_reference");
                if (named.Length == 1 && !selected && !denied && !pairing && !pull && !Hit("correction", s) &&
                    !(noun && asked || choosing && (Hit("item_order", s) || Has(s, "for me", "put me down for",
                        "i'd sooner have", "mind grabbing", "我挑", "我想", "我拿", "就选", "这回我", "就要",
                        "我就", "我要", "的吧", "麻烦你", "不对"))) && !ChoiceFragment()) return Ignore("mention");
                if (choosing || Hit("item_order", s) && (noun || named.Length != 0))
                {
                    var choice = Resolve(repair, pull && !replace);
                    if (choice.Route != null) return choice;
                }
                else if (named.Length != 0 || selected) return Ask("no_offer");
                if ((confident == "cancel" || intent == "cancel" && !query) && !physical)
                    return Stop("role_withdrawal");
                if (confident == "report") return Ignore("role_report");
                if (Hit("deixis", s) && (asked || intent != "aside" || !query) &&
                    !Has(s, "what's that", "what's this", "what is that", "what is this")) return Ask("missing_reference");
                if (intent == "aside" || query && !Hit("unclear", s)) return Talk("unrelated");
                if (Hit("unclear", s) || asked || intent == "select" || intent == "unclear" || noun) return Ask("no_reference");
                return Talk("unrelated");
            }
        }
    }
}
