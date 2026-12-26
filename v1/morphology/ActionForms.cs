using System;
using System.Collections.Generic;
using System.Linq;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
// EXPRESSIONS
        static readonly Dictionary<string,string> FormRoots = new Dictionary<string,string>(StringComparer.Ordinal)
        {
// IRREGULAR
        };

        // Reverse spelling changes only in the slot licensed by the clause.
        // Each candidate still needs the entire registered phrase, including
        // its particle. The same canonical spelling with two owners is a veto.
        string FormOwner(string word, string tail, string part, int ending, bool fragment = false)
        {
            var ids = new HashSet<string>(StringComparer.Ordinal);
            void Test(string root)
            {
                string term = root + tail;
                if (ToneStop.IsMatch(term) || FormRestricted.IsMatch(term)) return;
                if (fragment)
                {
                    PhraseVote(ids,"w" + root);
                    return;
                }
                void Literal(string candidate)
                {
                    if (phraseIndex.TryGetValue("l" + candidate, out var key))
                        PhraseVote(ids, "e" + key);
                }
                Literal(term);
                if (tail != "") Literal(root + " it" + tail);
                // A particle and an infinitive can co-occur. Neither half
                // alone is evidence: require the host to spell both forms
                // with this exact root, and require their owners to agree.
                int purpose = tail.IndexOf(" to ", StringComparison.Ordinal);
                if (purpose > 0 && tail.IndexOf(' ',1) == purpose)
                {
                    var left = root + tail.Substring(0,purpose);
                    var right = root + tail.Substring(purpose);
                    if (phraseIndex.ContainsKey("l" + left) && phraseIndex.ContainsKey("l" + right))
                    {
                        Literal(left);
                        Literal(right);
                    }
                }
                if (part != "")
                {
                    Literal(root + " " + part + tail);
                    Literal(root + " the " + part + tail);
                }
            }
            if (ending == 0) Test(word);
            else if (ending == 2 && FormRoots.TryGetValue(word, out var irregular)) Test(irregular);
            else
            {
                string stem = word.Substring(0,word.Length-ending);
                int i = stem.Length - 1;
                Test(stem);
                Test(stem + "e");
                if (i > 1 && stem[i] == stem[i-1]) Test(stem.Substring(0,i));
                if (ending == 2 && stem[i] == 'i') Test(stem.Substring(0,i) + "y");
                if (ending == 3 && stem[i] == 'y') Test(stem.Substring(0,i) + "ie");
            }
            if (ids.Count != 1) return "";
            var id = ids.First();
            return part == "" || PhraseKey("w" + part) == id ? id : "";
        }

        Result ReadActionForm(Utterance u, string text, TurnContext frame, long tick, string offered, Result reply)
        {
            string line = u.Line;
            if (reply.Reason == "pending_authorization" || reply.Reason == "condition_unverified" ||
                reply.Reason == "final_withdrawal" || reply.Reason == "withdrawn_tail" ||
                reply.Reason == "last_sentence" || reply.Reason == "group_withdrawal" ||
                reply.Reason == "closing_withdrawal" || reply.Reason == "missing_selection" ||
                reply.Reason == "unavailable" || reply.Reason == "not_available") return null;
            bool progressive = line.Contains("ing ");
            bool passive = line.Contains("get ") || line.Contains("have ") ||
                line.Contains("need ") || line.Contains("want ") || line.Contains("like ");
            bool split = u.Names.Count > 0 && u.Names[0].Position + 3 < line.Length &&
                line[u.Names[0].Position+1] == ' ';
            bool carried = reply.Route == "preview" && offered != "" && offered == reply.Verb;
            bool compound = reply.Route == "preview" && u.Actions.Count == 1 && u.Actions[0].Alias.Contains(" ");
            if (!progressive && !passive && !split && !carried && !compound) return null;
            if (reply.Route == "preview" && u.Names.Count > 0 && (FormUnresolved.IsMatch(line) ||
                (carried || progressive || passive) && FormPaused.IsMatch(line)))
                return Hold("unresolved_action_form");
            if (!progressive && !passive && !split) return null;
            if (u.Names.Count != 1 || u.Collision || u.Names[0].Ids.Count != 1)
                return carried && FormIntroduced.IsMatch(line)
                    ? Hold("unresolved_action_form") : null;

            string words = Guard15Words(line,u,0);
            if (reply.Route != "cancel" && words.IndexOf(' ') > 0)
            {
                var topic = FormTopic.Match(words);
                if (topic.Success && !FormRestricted.IsMatch(words))
                {
                    string direct = FormOwner(topic.Groups[1].Value,topic.Groups[2].Value,"",0);
                    if (direct == "" || u.Verbs.Count > 1 || u.Verbs.Count == 1 && !u.Verbs.Contains(direct))
                        return Hold("unresolved_topic_form");
                    return BindEditPair(direct,u.Names[0].Ids.First(),"topic_action_form",text,frame,tick);
                }
            }
            string word = "", part = "", tail = "", dismissed = "";
            int ending = 0;
            bool edit = false;
            if (passive)
            {
                var match = FormPassive.Match(words);
                if (match.Success)
                {
                    dismissed = match.Groups[1].Value;
                    part = match.Groups[2].Value;
                    word = match.Groups[3].Value;
                    tail = match.Groups[4].Value;
                    ending = 2;
                    if (dismissed != "")
                    {
                        if (offered == "" || !match.Groups[5].Success ||
                            FormOwner(dismissed,"","",3) != offered)
                            return Hold("unverified_withdrawal","cancel");
                        edit = true;
                    }
                }
            }
            if (word == "" && progressive)
            {
                var match = FormGerund.Match(words);
                if (match.Success)
                {
                    edit = match.Groups[1].Success;
                    word = match.Groups[2].Value;
                    tail = match.Groups[3].Value + match.Groups[4].Value;
                    ending = 3;
                }
            }
            if (word == "" && split && (reply.Route != "preview" || carried && u.Actions.Count == 0))
            {
                var match = FormSplit.Match(words);
                if (match.Success && match.Groups[2].Success)
                {
                    word = match.Groups[1].Value;
                    tail = match.Groups[2].Value;
                }
            }
            if (word == "" || FormRestricted.IsMatch(words) || reply.Route == "cancel" && !edit)
                return carried && FormIntroduced.IsMatch(words)
                    ? Hold("unresolved_action_form") : null;
            string op = FormOwner(word,tail,part,ending);
            // An infinitive inside the registered complement may itself be
            // an alias. It cannot displace the head of the whole predicate.
            bool nested = u.Actions.Count == 1 && u.Actions[0].Position > u.Names[0].Position &&
                tail.EndsWith(" to " + u.Actions[0].Alias,StringComparison.Ordinal);
            if (op == "" || u.Verbs.Count > 1 || u.Verbs.Count == 1 && !u.Verbs.Contains(op) && !nested ||
                dismissed != "" && op == offered)
            {
                if (dismissed != "") return Hold("unverified_withdrawal","cancel");
                // Causative get/have can introduce a destination instead
                // of an action. The result-state reader owns those frames.
                if (ending == 0) return carried && word != "get" && word != "have" && phraseIndex.ContainsKey("w" + word)
                    ? Hold("unresolved_action_form") : null;
                // A weak stem cannot issue a receipt. It may leave an
                // existing, independently supported reading undisturbed.
                if (reply.Route == "cancel" || part != "" && offered == "" && u.Actions.Count == 1 &&
                    u.Actions[0].Alias == word || tail == "" && part == "" && offered != "" &&
                    FormOwner(word,"","",ending,true) == offered) return null;
                return Hold("unresolved_action_form");
            }
            string target = u.Names[0].Ids.First();
            if (reply.Route == "preview" && reply.Verb == op && reply.TargetId == target) return reply;
            return BindEditPair(op,target,"registered_action_form",text,frame,tick);
        }
    }
}
