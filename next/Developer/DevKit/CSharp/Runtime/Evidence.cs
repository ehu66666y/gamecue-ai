using System;
using System.Linq;
using S = LSM.GameAI.Cooperation.SpeechSignals;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        // The public dictionary gives a second check on missing or changed
        // names in Ask. These proposals still require a live, matching item.
        Result Evidence(long scope, ScopedTurn first, Utterance u, TurnContext frame, long tick,
            string prior, double[] x, bool request, bool fresh)
        {
            int a = u.Actions.Count, n = u.Names.Count;
            string line = u.Line;
            if (a == 0 && n == 0 && ((scope & 536870912L) != 0 && S.ProofWithdrawal.IsMatch(line,u.Scan))) return Hold("withdrawn","cancel");
            if ((prior != "" || a > 0) && n == 0 && ((scope & 1073741824L) != 0 && S.ProofConsent.IsMatch(line,u.Scan)))
                return Hold("which_object");
            if (!fresh && !request && !S.PhrasePauseNow.IsMatch(line,u.Scan))
            {
                if (((scope & 2147483648L) != 0 && S.ProofState.IsMatch(line,u.Scan))) return Hold("observation","none");
                if (prior != "" && a == 0 && n == 1 && !u.Collision &&
                    Top(x,10,3,0.5) && !((scope & 1024L) != 0 && S.RoleSelectAgain.IsMatch(line,u.Scan)) && !((scope & 16L) != 0 && S.RoleStopHint.IsMatch(line,u.Scan)))
                    return Hold("observed_offer","none");
            }
            if (glossary == null || n == 0 || n > 2 || a > 1 || a == 1 && u.Verbs.Count != 1 ||
                first.Reason == "verb_collision" || first.Reason == "missing_axis" ||
                S.PhrasePauseNow.IsMatch(line,u.Scan) || ((scope & 68719476736L) != 0 && S.ProofConditional.IsMatch(line,u.Scan)))
                return null;
            string action = a == 0 ? prior : u.Verbs.First();
            if (n == 1 && !u.Collision && a == 0 && first.Route != "preview")
            {
                var joined = Across(line,u.Names[0],true);
                if (joined != "" && (prior == "" || prior == joined) &&
                    !((scope & 2L) != 0 && S.RolePast.IsMatch(line,u.Scan)) && !((scope & 1L) != 0 && S.RoleFact.IsMatch(line,u.Scan)) && !((scope & 2048L) != 0 && S.RoleDeferred.IsMatch(line,u.Scan)))
                    return NamedChoice(u.Names[0],"phrasal_verb",frame,tick,joined);
            }
            if (action == "" || prior != "" && action != prior) return null;
            if (n == 2 && a == 1)
            {
                var left = u.Names[0];
                var right = u.Names[1];
                if (left.Ids.Count == 1 && right.Ids.Contains(left.Ids.First()) &&
                    ((scope & 17179869184L) != 0 && S.ProofPrefix.IsMatch(line,u.Scan)))
                    return NamedChoice(left,"specific_name",frame,tick,action);
                if (u.Targets.Count == 2 && !u.Collision && Top(x,10,1,0.5) && ((scope & 34359738368L) != 0 && S.ProofReplace.IsMatch(line,u.Scan)))
                    return NamedChoice(right,"explicit_replacement",frame,tick,action);
            }
            if (u.Collision || n != 1) return null;
            if (prior != "" && ((scope & 4294967296L) != 0 && S.ProofSingleChoice.IsMatch(line,u.Scan)))
                return NamedChoice(u.Names[0],"explicit_reply",frame,tick,action);
            if (a == 1 && ((scope & 8589934592L) != 0 && S.ProofAsk.IsMatch(line,u.Scan)))
                return NamedChoice(u.Names[0],"spoken_request",frame,tick,action);
            return null;
        }
    }
}
