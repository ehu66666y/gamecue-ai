using System;
using System.Collections.Generic;
using System.Linq;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        static class Aspect
        {
// EXPRESSIONS
            internal static readonly (int Head, int Part, string Kind)[] Branches =
            {
// POSITIONS
            };
        }

        // One edit of the spoken predicate, never a recursive expansion.
        // Keep both candidates when two independent spellings are possible.
        static List<string> AspectForms(string word)
        {
            var forms = new List<string>(6) { word };
            var counted = Aspect.Measure.Match(word);
            if (counted.Success)
            {
                string head = counted.Groups[1].Value, tail = counted.Groups[2].Value;
                if (tail != "" || word == head + "一下" || word == head + "一次" || word == head + "一遍")
                    forms.Add(head + tail);
                if (word == head + "一个" + tail) forms.Add(head + "个" + tail);
                if (word == head + "下" + tail) forms.Add(head + "一下" + tail);
                if (head.Length == 1 && word == head + "一下")
                {
                    forms.Add(head + "一" + head);
                    forms.Add(head + head);
                }
            }
            var shortForm = Aspect.Contract.Match(word);
            if (shortForm.Success) forms.Add(word.Insert(1, "一"));
            if (!counted.Success && word.Length >= 2 && word.Length <= 7)
            {
                forms.Add(word.Insert(1, "个"));
                forms.Add(word.Insert(1, "一下"));
            }
            var repeated = Aspect.Repeat.Match(word);
            if (repeated.Success)
            {
                string head = repeated.Groups[1].Value, tail = repeated.Groups[2].Value;
                forms.Add(head + tail);
                forms.Add(head + "一下" + tail);
                forms.Add(head + "一" + head + tail);
                forms.Add(head + head + tail);
            }
            if (word.Length == 4 && word.Substring(0,2) == word.Substring(2))
                forms.Add(word.Substring(0,2));
            if (word.Length >= 3 && word.EndsWith("点", StringComparison.Ordinal))
                forms.Add(word.Substring(0, word.Length-1));
            var nominal = Aspect.Nominal.Match(word);
            if (nominal.Success) forms.Add(nominal.Groups[1].Value);
            return forms;
        }

        // Only exact, non-conflicting dictionary witnesses are sufficient.
        // Index "c" contains complete multi-character entries. A singleton
        // additionally requires its own visible action span in this turn.
        bool AspectAction(string word, Utterance u, out string op)
        {
            op = "";
            foreach (string form in AspectForms(word))
            {
                string id;
                if (form.Length == 1)
                {
                    var hit = u.Actions.FirstOrDefault(x => x.Alias == form);
                    if (hit == null) continue;
                    id = hit.Ids.First();
                }
                else if (!phraseIndex.TryGetValue("c"+form, out id)) continue;
                else if (AmbiguousPhrase(form)) return false;
                if (id == "" || op != "" && op != id || glossary.Longest(form,0) == form ||
                    u.Verbs.Count != 0 && !u.Verbs.Contains(id)) return false;
                // Both runtimes append addresses after building the action
                // index. A reconstructed word can collide with an address
                // even if no verbatim match was possible on the input.
                for (int i = vocabulary.Count-1; i >= 0 && vocabulary[i].role == Address; --i)
                    if (vocabulary[i].alias == form) return false;
                op = id;
            }
            return true;
        }

        Result ReadAspect(Utterance u, string text, TurnContext frame, long tick, string offered,
            string subject, Result reply)
        {
            int n = u.Names.Count;
            if (glossary == null || u.Collision || n > 2 ||
                u.Verbs.Count > 1 || u.Actions.Count > 2 || text.Length > 96 || text.IndexOf(' ') >= 0 ||
                n == 0 && (subject == "" || offered == "" || !u.Line.Contains("它"))) return null;
            switch (reply.Reason)
            {
                case "final_withdrawal": case "withdrawn_tail": case "last_sentence":
                case "group_withdrawal": case "closing_withdrawal": case "pending_authorization":
                case "unavailable": case "not_available": case "unseen_landmark":
                case "missing_selection": case "condition_unverified": case "alias_collision":
                    return null;
            }

            // Keep lexical material from the original input. An earlier
            // synthetic action tag may already have removed a classifier.
            string line = text;
            if (u.Line.Length != 0 && u.Line[0] == Address)
            {
                int width = 0;
                foreach (var row in vocabulary)
                    if (row.role == Address && row.alias.Length > width &&
                        line.StartsWith(row.alias,StringComparison.Ordinal)) width = row.alias.Length;
                if (width == 0) return null;
                line = Address + line.Substring(width);
            }
            int start = 0;
            for (int i = 0; i < Math.Max(n,1); ++i)
            {
                string name = n == 0 ? "它" : u.Names[i].Alias;
                int at = line.IndexOf(name,StringComparison.Ordinal);
                if (at < start || at != line.LastIndexOf(name,StringComparison.Ordinal)) return null;
                line = line.Substring(0,at) + Item + line.Substring(at + name.Length);
                start = at+1;
            }
            var indirect = Aspect.Indirect.Match(line);
            var match = Aspect.Clause.Match(indirect.Success ? indirect.Groups[1].Value : line);
            if (!match.Success) return null;
            foreach (var branch in Aspect.Branches)
            {
                if (!match.Groups[branch.Head].Success) continue;
                string kind = branch.Kind;
                if ((n == 2) != (kind == "repair") || n == 2 && u.Targets.Count != 2 ||
                    kind == "switch" && subject == "" || kind == "restart" && n != 0 ||
                    kind == "caution" && (n != 1 || u.Actions.Count != 1) ||
                    reply.Route == "cancel" && !((kind == "restart" || kind == "edit" ||
                    kind == "reason" && u.Actions.Count == 1) && reply.Reason == "withdrawn" ||
                    kind == "caution" && reply.Reason == "negated_request")) return null;
                string word = match.Groups[branch.Head].Value;
                if (branch.Part != 0) word += match.Groups[branch.Part].Value;
                if (kind == "causative") word = "让它" + word;
                if (Aspect.Risk.IsMatch(word)) return null;
                if (!AspectAction(word,u,out string op))
                    return reply.Route == "cancel" ? null : Hold("conflicting_expression");
                if (op == "") return null;
                if (indirect.Success) return Hold("indirect_predicate","none");
                if (kind == "question") return Hold("unconfirmed_question");
                if (subject == "" && offered != "" && offered != op)
                    return kind == "named" && PhraseKey("c"+word) == "" ? Hold("unresolved_operation") : null;
                if (reply.Route == "preview") return null;
                string id = n == 0 ? subject : u.Names[n-1].Ids.First();
                return BindEditPair(op,id,"registered_predicate",text,frame,tick);
            }
            return null;
        }
    }
}
