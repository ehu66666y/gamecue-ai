using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;

namespace LSM.GameAI
{
    [Serializable]
    public sealed class DialogueCatalog
    {
        public int version;
        public DialogueOption[] choices;
        public string[] stops, uncertain, fallback;
        public DialogueFact[] facts;
    }

    [Serializable]
    public sealed class DialogueOption
    {
        public string id;
        public string[] phrases;
    }

    [Serializable]
    public sealed class DialogueFact
    {
        public string id;
        public string[] phrases, anchors, exclude, labels, answers;
    }

    public sealed class DialogueTurn
    {
        public string Route { get; }
        public string Choice { get; }
        public string Text { get; }
        public string Source { get; }
        public string Fact { get; }
        internal DialogueTurn(string route, string choice = "", string text = "", string source = "", string fact = "")
        {
            Route = route;
            Choice = choice;
            Text = text;
            Source = source;
            Fact = fact;
        }
    }

    public sealed class AsideEvent
    {
        public string Context { get; }
        public string Source { get; internal set; }
        public string Fact { get; internal set; }
        public double ElapsedMs { get; internal set; }
        internal AsideEvent(string context) { Context = context; }
    }

    // One instance per actor and save. Call from the host thread. A provider can
    // complete only the exact turn it received. No result grants action authority.
    public sealed class SideDialogue
    {
        readonly Dictionary<string,string> choices = new Dictionary<string,string>();
        readonly Dictionary<string,string> phrases = new Dictionary<string,string>();
        readonly Dictionary<string,DialogueFact> facts = new Dictionary<string,DialogueFact>();
        readonly Queue<AsideEvent> events = new Queue<AsideEvent>();
        readonly string[] stops, uncertain;
        readonly string fallback;
        readonly int locale;
        readonly Stopwatch timer = new Stopwatch();
        DialogueTurn active;
        AsideEvent current;
        string candidate;
        int budget;
        public IReadOnlyList<AsideEvent> Events => events.ToArray();

        static string Key(string text, bool question = false) =>
            text.Trim().ToLowerInvariant().Replace('’','\'').TrimEnd((question ? "。.!！?？" : "。.!！").ToCharArray()).TrimEnd();

        static string[] Terms(string[] list)
        {
            if (list == null || list.Length > 64 || list.Any(x => !Rules.PlainLine(x,64)))
                throw new ArgumentException("Invalid phrases.");
            return (string[])list.Clone();
        }

        static void Index(Dictionary<string,string> table, string id, string[] list, bool question)
        {
            Rules.Identifier(id,64,"id");
            if (list == null || list.Length == 0 || table.ContainsValue(id)) throw new ArgumentException("Missing or duplicate ID.");
            foreach (var phrase in Terms(list))
            {
                var key = Key(phrase,question);
                if (key.Length == 0) throw new ArgumentException("Empty key.");
                table.Add(key,id);
            }
        }

        public SideDialogue(DialogueCatalog pack, int languageIndex = 0)
        {
            locale = languageIndex;
            if (pack == null || pack.version != 1 || pack.choices == null || pack.choices.Length > 32 ||
                pack.facts == null || pack.facts.Length > 32 || locale < 0 || pack.fallback == null ||
                locale >= pack.fallback.Length || !Rules.PlainLine(pack.fallback[locale],256))
                throw new ArgumentException("Invalid dialogue catalog.");
            stops = Terms(pack.stops);
            uncertain = Terms(pack.uncertain);
            fallback = pack.fallback[locale];
            foreach (var c in pack.choices)
            {
                if (c == null) throw new ArgumentException("Invalid option.");
                Index(choices,c.id,c.phrases,false);
            }
            foreach (var f in pack.facts)
            {
                if (f == null || f.answers == null || f.labels == null || locale >= f.answers.Length ||
                    locale >= f.labels.Length || !Rules.PlainLine(f.answers[locale],256) || !Rules.PlainLine(f.labels[locale],128))
                    throw new ArgumentException("Invalid fact.");
                Index(phrases,f.id,f.phrases,true);
                facts.Add(f.id,new DialogueFact { id=f.id, anchors=Terms(f.anchors), exclude=Terms(f.exclude),
                    answers=(string[])f.answers.Clone(), labels=(string[])f.labels.Clone() });
            }
        }

        public void Invalidate()
        {
            if (active != null) Finish("superseded");
        }

        DialogueTurn Finish(string source, string id = "", string text = null)
        {
            active = null;
            current.ElapsedMs = timer.Elapsed.TotalMilliseconds;
            current.Source = source;
            current.Fact = id;
            return new DialogueTurn("unrelated",text:text ?? (id == "" ? fallback : facts[id].answers[locale]),source:source,fact:id);
        }

        public DialogueTurn Turn(string input, string context, bool waiting = true, string mode = "offline", int budgetMs = 120)
        {
            Invalidate();
            timer.Restart();
            Rules.Identifier(context,64,nameof(context));
            if (!Rules.PlainLine(input,256)) return new DialogueTurn("clarify");
            var plain = Key(input,true);
            foreach (var stop in stops)
            {
                var key = Key(stop);
                if (plain == key || (plain.Length > key.Length && plain.StartsWith(key,StringComparison.Ordinal) &&
                    " ，,。.!！、".IndexOf(plain[key.Length]) >= 0)) return new DialogueTurn("cancel");
            }
            if (waiting && choices.TryGetValue(Key(input), out var choice)) return new DialogueTurn("choice",choice);
            if (plain.Length == 0 || choices.ContainsKey(plain) || uncertain.Contains(plain)) return new DialogueTurn("clarify");
            current = new AsideEvent(context) { Source="pending", Fact="" };
            if (events.Count == 32) events.Dequeue();
            events.Enqueue(current);
            if (phrases.TryGetValue(plain,out var exact)) return Finish("authored",exact);
            candidate = "";
            foreach (var f in facts.Values)
            {
                if (!f.anchors.Any(x => Affordances.Contains(plain,x))) continue;
                if (candidate != "" || f.exclude.Any(x => Affordances.Contains(plain,x))) return Finish("ambiguous");
                candidate = f.id;
            }
            if (budgetMs <= 0 || !(mode == "text" || (mode == "rank" && candidate != ""))) return Finish("unknown");
            if (mode == "text") candidate = null;
            budget = Math.Min(budgetMs,3000);
            return active = new DialogueTurn("unrelated",text:fallback,source:"pending");
        }

        public DialogueTurn Expire() => active != null && timer.Elapsed.TotalMilliseconds >= budget ? Finish("timeout") : null;

        public DialogueTurn Complete(DialogueTurn ticket, string value)
        {
            if (ticket == null || ticket != active) return null;
            var expired = Expire();
            if (expired != null) return expired;
            if (candidate == null && Rules.PlainLine(value,256)) return Finish("provider",text:value);
            if (candidate != null && value == candidate) return Finish("model",value);
            return Finish("rejected");
        }

        // Host supplies observed distances from the chosen origin, in a common unit.
        public static ObservedItem Pick(IReadOnlyList<ObservedItem> rows, bool farthest = false, float tie = 0.01f)
        {
            if (rows == null || rows.Count > 32 || !(tie >= 0 && tie < float.PositiveInfinity)) return null;
            var seen = new HashSet<string>();
            ObservedItem winner = null;
            float best = float.PositiveInfinity, second = float.PositiveInfinity;
            foreach (var row in rows)
            {
                if (row == null || !seen.Add(row.Id)) return null;
                float score = farthest ? -row.Distance : row.Distance;
                if (score < best) { second = best; best = score; winner = row; }
                else if (score < second) second = score;
            }
            return second - best > tie ? winner : null;
        }
    }
}
