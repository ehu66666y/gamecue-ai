using System.Linq;
using S = LSM.GameAI.Cooperation.SpeechSignals;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        // A target comes only from a prior displayed preview on a matching
        // observation. A host question alone supplies no referent.
        Result ContinueTurn(Utterance u, TurnContext frame, long tick, string prior, string subject)
        {
            int n = u.Names.Count, a = u.Actions.Count;
            string line = u.Line, verb = prior, id = subject, reason = "same_target";
            if (n == 0 && a == 0)
                return S.ChatTentative.IsMatch(line,u.Scan) ? Hold("unfinished_edit") : null;
            if (n > 2 || a > 2 || u.Actions.Any(v => v.Ids.Count != 1)) return null;
            if (n == 1 && a == 0 && S.ChatSwap.IsMatch(line,u.Scan))
            {
                var possibilities = u.Names[0].Ids;
                if (possibilities.Count != 2 || !possibilities.Contains(subject)) return Hold("other_unknown");
                id = possibilities.First(x => x != subject);
                reason = "other_in_pair";
            }
            else if (u.Collision) return null;
            else if (n == 1 && a == 1 && S.ChatShift.IsMatch(line,u.Scan))
                return NamedChoice(u.Names[0],"new_instruction",frame,tick,u.Actions[0].Ids.First());
            else if (n == 1 && a == 0 && S.ChatShiftNoun.IsMatch(line,u.Scan))
            {
                if (u.Names[0].Ids.Contains(subject)) return Hold("same_reference");
                return NamedChoice(u.Names[0],"new_target",frame,tick,prior);
            }
            else if (n == 2 && a == 0 && S.ChatShiftPair.IsMatch(line,u.Scan))
            {
                if (!u.Names[0].Ids.Contains(subject) || u.Names[1].Ids.Contains(subject)) return Hold("wrong_antecedent");
                return NamedChoice(u.Names[1],"switched_reference",frame,tick,prior);
            }
            else if (n == 2 && a == 1 && S.ChatKeepPair.IsMatch(line,u.Scan))
            {
                if (u.Names[0].Ids.Overlaps(u.Names[1].Ids)) return Hold("same_assignment","cancel");
                return NamedChoice(u.Names[0],"first_affirmed",frame,tick,u.Actions[0].Ids.First());
            }
            else if (n != 0) return null;
            else if (S.ChatTentativeReport.IsMatch(line,u.Scan)) return Hold("question_scope","none");
            else if (a == 1 && S.ChatPronoun.IsMatch(line,u.Scan)) verb = u.Actions[0].Ids.First();
            else if (a == 2 && (S.ChatRetarget.IsMatch(line,u.Scan) || S.ChatKeepFirst.IsMatch(line,u.Scan)))
            {
                int chosen = S.ChatRetarget.IsMatch(line,u.Scan) ? 1 : 0;
                verb = u.Actions[chosen].Ids.First();
                if (u.Actions[1-chosen].Ids.Contains(verb)) return Hold("same_assignment","cancel");
            }
            else return null;

            foreach (var item in frame.Items)
            {
                if (item.Id != id) continue;
                if (!item.Verbs.Contains(verb)) return Hold("not_available");
                // Re-resolve the visible label through the ordinary live reader.
                // No ID substitution into an old receipt, even for pronouns.
                var fresh = live.Ask(item.Label,frame,tick,verb);
                if (fresh.Route == "preview" && fresh.Verb == verb && fresh.TargetId == id)
                    return new Result(fresh,reason);
                break;
            }
            return Hold("unconfirmed");
        }
    }
}
