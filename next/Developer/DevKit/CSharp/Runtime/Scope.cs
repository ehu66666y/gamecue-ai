using System;
using System.Linq;
using S = LSM.GameAI.Cooperation.SpeechSignals;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        // Keep vetoes ahead of all positive paths. In particular, detecting
        // both a verb and an item in a factual question is not consent.
        Result ScopeOfRequest(ScopedTurn first, Utterance u, TurnContext frame, long tick,
                              string prior, double[] scores, bool canceled)
        {
            var line = u.Line;
            int a = u.Actions.Count, n = u.Names.Count;
            if (!canceled)
            {
                if (S.ScopeStop.IsMatch(line,u.Scan)) return Hold("withdrawn","cancel");
                bool query = line.Contains("?") || line.Contains("吗") || line.Contains("么");
                if (query && !S.PhrasePauseNow.IsMatch(line,u.Scan))
                {
                    if (S.ScopeInfoEn.IsMatch(line,u.Scan)) return Hold("information","none");
                    bool vote = a == 1 && n == 1 && Top(scores,0,3) && Top(scores,5,3) && Top(scores,10,3);
                    if ((vote || n != 0 && a != 0 && S.ScopeQuestion.IsMatch(line,u.Scan)) && !S.ScopeCourtesy.IsMatch(line,u.Scan))
                        return Hold("information","none");
                }
            }
            if (glossary == null || n == 0 || n > 3 || a > 2 || u.Verbs.Count > 1 ||
                first.Reason == "verb_collision" || first.Reason == "missing_axis") return null;
            var verb = a == 0 ? prior : u.Verbs.First();
            if (verb == "" || prior != "" && verb != prior) return null;
            bool pair = Top(scores,0,0) && Top(scores,5,0);
            bool request = Top(scores,10,0);
            bool corrected = Top(scores,10,1);
            Span name = u.Names[n-1];
            string reason;
            if (n == 2 && !canceled && a <= 1 && u.Names[0].Ids.Count == 1 &&
                u.Names[1].Ids.IsProperSupersetOf(u.Names[0].Ids) &&
                u.Actions.All(s => s.Ids.Count == 1) && S.ScopeJoin.IsMatch(line,u.Scan))
            {
                // A single observed name, qualified by a category containing
                // that name. A category alone cannot identify the object.
                name = u.Names[0];
                reason = "qualified_name";
            }
            else if (n == 1 && !u.Collision && a == 1 && !canceled && S.ScopeDirect.IsMatch(line,u.Scan))
                reason = "request_scope";
            else if (n == 1 && !u.Collision && a == 0 && (pair && request || request && prior != "" &&
                (line.StartsWith("please do",StringComparison.Ordinal) || line.StartsWith("yes please",StringComparison.Ordinal))) &&
                S.ScopeAgree.IsMatch(line,u.Scan) && (!canceled || line.Contains("别的") || line.Contains("其余的") || line.Contains("其他的")))
                reason = "reply_scope";
            else if (n >= 2 && name.Ids.Count == 1 && u.Names[0].Ids.Count == 1 &&
                !name.Ids.Overlaps(u.Names[0].Ids) && (n == 2 || u.Names[1].Ids.IsProperSupersetOf(u.Names[0].Ids)) &&
                u.Actions.All(s => s.Ids.Count == 1) && corrected && Top(scores,0,0) && S.ScopeSelfRepair.IsMatch(line,u.Scan))
                reason = "replacement_scope";
            else return null;
            if (first.Route == "preview" && !name.Ids.Contains(first.TargetId))
                return reason == "replacement_scope" && S.ProofReplace.IsMatch(line,u.Scan) ? null : Hold("conflicting");
            return NamedChoice(name,reason,frame,tick,verb);
        }
    }
}
