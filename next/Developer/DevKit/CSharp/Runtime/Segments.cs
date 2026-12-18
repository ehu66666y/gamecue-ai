using System;
using System.Linq;
using S = LSM.GameAI.Cooperation.SpeechSignals;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        // Only the host can establish the sense of an abbreviated verb.
        bool OfferedInitial(char initial, string offered, bool declining = false)
        {
            bool any = false;
            foreach (var entry in vocabulary)
            {
                if (entry.role != Verb || entry.alias.Length == 0 || entry.alias[0] != initial) continue;
                if (entry.key == offered) any = true;
                else if (!declining) return false;
            }
            return any;
        }

        static int LastBreak(string line, int start)
        {
            for (int i = start - 1; i >= 0; --i)
                if (",.;!?…—".IndexOf(line[i]) >= 0) return i;
            return -1;
        }

        // Re-read at most one final, independently scoped clause, without the
        // earlier turn. An earlier class vote never establishes a new target.
        bool FinalRequest(string line, int at, bool answer)
        {
            int split = LastBreak(line,at);
            if (split < 0) return false;
            string tail = line.Substring(split+1).Trim();
            if (tail.Length == 0) return false;
            var y = head.Scores(tail,answer,true);
            return Top(y,0,0) && Top(y,5,0) && (Top(y,10,0) || Top(y,10,1));
        }

        Result Segments(ScopedTurn first, Utterance u, TurnContext frame, long tick,
            string prior, double[] x, bool canceled)
        {
            int a = u.Actions.Count, n = u.Names.Count;
            string line = u.Line;
            if (u.Collision || n > 3 || a > 2 || line.Length > 152 || u.Verbs.Count > 1 ||
                first.Reason == "verb_collision" || first.Reason == "missing_axis") return null;
            bool offered = prior != "";
            if (!canceled)
            {
                if (n == 0 && a == 0 && S.ClauseKeep.IsMatch(line,u.Scan)) return Hold("continuation","none");
                if (n == 1 && first.Reason == "exclude" && !S.ClauseAlternative.IsMatch(line,u.Scan))
                    return Hold("need_positive_choice");
                if ((a > 0 || n > 0) && !S.PhrasePauseNow.IsMatch(line,u.Scan))
                {
                    if (S.ClauseDiscuss.IsMatch(line,u.Scan)) return Hold("discussion","none");
                    if (S.ClauseLater.IsMatch(line,u.Scan)) return Hold("not_now","none");
                }
            }
            if (n == 0 && a == 0 && offered && !canceled)
            {
                if (S.ClauseDecline.IsMatch(line,u.Scan) && !S.PhraseQuoted.IsMatch(line,u.Scan))
                    return Hold("offer_declined","cancel");
                if (S.ClauseNoShort.IsMatch(line,u.Scan) && line.IndexOf('不') >= 0 &&
                    OfferedInitial(line[line.IndexOf('不')+1],prior,true)) return Hold("offer_declined","cancel");
                if (S.ClauseYesOpen.IsMatch(line,u.Scan)) return Hold("which_object");
            }
            if (!canceled && n <= 1 && a <= 1 && first.Route != "preview" &&
                (line.Contains(" is ") || line.Contains(" takes ") || line.Contains(" \ue000 ")) &&
                S.ClauseBystander.IsMatch(line,u.Scan)) return Hold("observation","none");
            if (glossary == null || n == 0 && a == 0) return null;
            string action = a == 0 ? prior : u.Verbs.First();
            if (action == "" || offered && prior != action) return null;
            bool pair = Top(x,0,0) && Top(x,5,0);
            if (n == 0 && a == 1 && pair && Top(x,10,0) && S.ClauseSpatial.IsMatch(line,u.Scan))
            {
                // Only the anchored positive spatial grammar can get here.
                return Viewpoint(ScopeCandidates(line),u,frame,tick,action);
            }
            if (n == 0) return null;
            Span last = u.Names[n-1];
            if (last.Ids.Count != 1 || first.Route == "preview" && !last.Ids.Contains(first.TargetId)) return null;
            bool choice = n == 1 && a == 0 && offered && !canceled && pair;
            bool repair = n >= 2 && u.Targets.Count == 2 && !u.Names[0].Ids.Contains(last.Ids.First()) &&
                (n < 3 || last.Ids.Contains(u.Names[1].Ids.First())) && Top(x,10,1,1) &&
                S.ClauseChange.IsMatch(line,u.Scan);
            bool explicitAsk = n == 1 && a == 1 && Top(x,10,0) && S.ClauseIndependent.IsMatch(line,u.Scan);
            if (!choice && !repair && !explicitAsk) return null;
            if (choice)
            {
                if (S.ClauseAcceptShort.IsMatch(line,u.Scan) && last.Position > 0)
                    return OfferedInitial(line[last.Position-1],prior) ?
                        NamedChoice(last,"short_reply",frame,tick,action) : Hold("unclear_verb");
                if (!S.ClauseYesTarget.IsMatch(line,u.Scan) || S.PhraseNegated.IsMatch(line,u.Scan)) return null;
            }
            if (repair && !pair && !FinalRequest(line,last.Position,a==0)) return null;
            if (explicitAsk && !pair && (!offered || u.Actions[0].Position < last.Position)) return null;
            return NamedChoice(last,repair ? "revised_choice" : choice ? "affirmed_choice" : "directive",
                               frame,tick,action);
        }
    }
}
