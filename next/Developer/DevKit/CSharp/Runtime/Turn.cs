using System;
using System.Linq;
using S = LSM.GameAI.Cooperation.SpeechSignals;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        // Final control words have their own scope. "Don't stop" retires the
        // previous ticket like any edit and never resumes a canceled transaction.
        Result ControlTurn(string text, string route)
        {
            if (S.EdgeQuotedTurn.IsMatch(text)) return Hold("quoted_turn","none");
            if (S.EdgeLastHalt.IsMatch(text)) return Hold("withdrawn","cancel");
            if (S.EdgePassControl.IsMatch(text) && !S.EdgeIndirectControl.IsMatch(text))
                return Hold("takeover","cancel");
            if (S.EdgeProceed.IsMatch(text)) return Hold("continuation","none");
            bool report = S.EdgeReported.IsMatch(text);
            if (!report && !S.PhraseQuoted.IsMatch(text))
            {
                if (S.EdgeHandoff.IsMatch(text)) return Hold("takeover","cancel");
                if (S.EdgeHalt.IsMatch(text)) return Hold("withdrawn","cancel");
            }
            if (report && !S.PhrasePauseNow.IsMatch(text) && !S.EdgeRestated.IsMatch(text))
                return Hold("observed","none");
            if (route == "preview" && S.EdgeExternal.IsMatch(text)) return Hold("missing_reference");
            return null;
        }

        // These forms accept a whole utterance, not a suffix or a substring.
        // Interpret a positive replacement only with exactly the same verb on
        // both sides. The normal live read still owns permission and receipt.
        Result ResolveTurn(Utterance u, TurnContext frame, long tick, string offered, bool canceled)
        {
            string line = u.Line;
            int n = u.Names.Count, a = u.Actions.Count;
            if (n == 2 && S.EdgeBoth.IsMatch(line,u.Scan)) return Hold("withdrawn","cancel");
            bool contrast = a == 2 && n == 2 && S.EdgeContrast.IsMatch(line,u.Scan);
            bool repair = a == 0 && n == 2 && offered != "" && S.EdgeRepair.IsMatch(line,u.Scan);
            if (n > 0 && a == 0 && offered != "" && S.EdgeChoiceConflict.IsMatch(line,u.Scan))
                return Hold("which_object");
            if (canceled && !contrast && !repair) return null;
            if (!contrast && !repair)
            {
                if (S.EdgeNarrative.IsMatch(line,u.Scan) && !S.PhraseFreshClause.IsMatch(line,u.Scan))
                    return Hold("observed","none");
                if ((a > 0 || offered != "") && !S.PhraseQuoted.IsMatch(line,u.Scan) &&
                    !S.PhraseNegated.IsMatch(line,u.Scan) && !S.PhraseFinished.IsMatch(line,u.Scan))
                {
                    if (S.EdgeExternal.IsMatch(line,u.Scan) || S.EdgeRelation.IsMatch(line,u.Scan)) return Hold("missing_reference");
                    if (S.EdgeDeictic.IsMatch(line,u.Scan)) return Hold("which_object");
                }
                if (a != 0 || n != 1 || offered == "" || !S.EdgeChoice.IsMatch(line,u.Scan)) return null;
            }
            if (glossary == null || u.Collision || u.Targets.Count != n) return null;
            string action = offered;
            if (contrast)
            {
                if (u.Verbs.Count != 1 || offered != "" && !u.Verbs.Contains(offered)) return null;
                action = u.Verbs.First();
            }
            var name = u.Names[n-1];
            var item = name.Ids.First();
            var check = live.Ask(name.Alias,frame,tick,action);
            if (check.Route != "preview" || check.Verb != action || check.TargetId != item) return Hold("unconfirmed");
            return new Result(check,contrast || repair ? "revised_choice" : "accepted_offer");
        }
    }
}
