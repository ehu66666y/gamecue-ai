using System;
using System.Collections.Generic;
using System.Linq;
using S = LSM.GameAI.Cooperation.SpeechSignals;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        Result Resolve(Result prior, Utterance u, string text, TurnContext frame, long tick,
            string offered, string subject)
        {
            var answer = Interpret(prior,u,text,frame,tick,offered,subject);
            string line = u.Line;
            if (glossary == null || text.Length > 160 || line.Length == 0 || line.IndexOf('\0') >= 0)
                return answer;
            var scoped=ReadContrast(u,offered,subject,text,frame,tick);
            if (scoped!=null) return scoped;
            var revision=Rebind(u,text,frame,tick,offered,subject);
            if (revision!=null) return revision;
            if (S.ClauseExtraQualifier.IsMatch(line,u.Scan) && !S.ClauseShortEnglish.IsMatch(line,u.Scan))
                return answer.Route=="preview" ? Hold("unresolved_modifier") : answer;
            bool edit = subject != "" && offered != "";
            if ((edit || u.Names.Count != 0) && (line.Contains(" one") || line.Contains("的")))
            {
                var brief = Shorthand(u,text,frame,tick,offered,subject);
                if (brief != null) return brief;
            }
            if (u.Targets.Count == 0)
            {
                var spatial = Bearing(answer,u,text,frame,tick,offered,edit);
                if (spatial != answer || spatial.Route == "preview" && (!edit || u.Verbs.Count <= 1)) return spatial;
            }
            return ResolveClauses(answer,u,text,frame,tick,offered,subject,edit);
        }

        // Resolve polarity before binding any ID. Aim and availability are
        // still determined by the current host, never by the classifier.
        Result ResolveClauses(Result answer, Utterance u, string text, TurnContext frame, long tick,
            string offered, string subject, bool edit)
        {
            string line = u.Line;
            int n = u.Names.Count, a = u.Actions.Count;
            bool active = answer.Route == "preview";
            bool stop = answer.Route == "cancel";
            if (offered == "" && n+a == 0 || n>3 || a>3 || u.Targets.Count>2 || u.Verbs.Count>2 ||
                (offered != "" && !HasVerb(offered))) return answer;
            switch (answer.Reason)
            {
                case "not_available": case "unavailable": case "missing_selection":
                case "unconfirmed": case "unseen_landmark": case "check_reference":
                case "unknown_verb": case "wrong_antecedent": case "outside_scope":
                case "condition_unverified": case "quoted_turn": case "aliased_actor":
                case "turn_expired": case "unresolved_modifier": case "takeover":
                case "continuation": case "final_stop": case "end_request":
                case "unresolved_reference": case "deferred": case "observation":
                case "descriptive": case "pending_decision": case "discussion":
                case "unclear_verb": case "unbound": case "undecided": case "missing_reference":
                case "reported_speech": case "observed": case "modifier":
                    return answer;
            }
            if ((active || n+a>0 || offered!="") && S.ClauseFinalWithdrawal.IsMatch(line,u.Scan) &&
                !S.TurnQuoted.IsMatch(line,u.Scan) && !S.ClauseFactual.IsMatch(line,u.Scan) &&
                !S.CueNarrator.IsMatch(line,u.Scan) && !S.TurnNarrative.IsMatch(line,u.Scan))
                return stop ? answer : Hold("withdrawn_tail","cancel");
            if (n>1 && a==0 && S.ClauseOpenEither.IsMatch(line,u.Scan) && answer.Route=="clarify")
                return answer;
            if (S.ClauseSecondThought.IsMatch(line,u.Scan))
                return active ? Hold("pending_object") : answer;
            if (!stop && S.ClauseLostTail.IsMatch(line,u.Scan))
                return Hold("incomplete_change");
            bool shared = false;
            foreach (var hit in u.Names) if (hit.Ids.Count > 1) shared = true;
            var z = SegmentHead.Shared.Scores(line,edit ? 2 : offered == "" ? 0 : 1,shared);
            int best=0;
            double runner=double.NegativeInfinity;
            for (int i=1;i<4;i++)
            {
                int below = i;
                if (z[i]>z[best]) { below=best; best=i; }
                runner=Math.Max(runner,z[below]);
            }
            double margin=z[best]-runner;
            if (n==0 && (offered!="" || a>0) && S.ClauseRevoke.IsMatch(line,u.Scan) &&
                !S.TurnQuoted.IsMatch(line,u.Scan) && !S.ClauseReplace.IsMatch(line,u.Scan))
                return Hold("withdrawn_turn","cancel");
            if (best != 0)
            {
                bool explicitStop=stop && (S.ChatLast.IsMatch(line,u.Scan) || S.ClauseRevoke.IsMatch(line,u.Scan));
                if (best==1 && !stop && margin>=0.75 &&
                    !S.TurnQuoted.IsMatch(line,u.Scan) && !S.ClauseFactual.IsMatch(line,u.Scan) &&
                    (offered!="" || a!=0 || active)) return Hold("clause_stop","cancel");
                if (best==2 && !explicitStop && (margin>=1.25 || S.ClauseFactual.IsMatch(line,u.Scan)) &&
                    (active || stop || !shared && answer.Route=="clarify")) return Hold("clause_report","none");
                if (best==3 && !explicitStop && (shared || margin>=1.65) &&
                    (!active || shared && answer.Reason!="qualified_name" || S.ClausePending.IsMatch(line,u.Scan)) &&
                    (!stop || !S.ClauseDenied.IsMatch(line,u.Scan) || S.ClausePending.IsMatch(line,u.Scan)))
                    return Hold("pending_choice");
                return answer;
            }
            if (n+a==0 || n==0 && !edit || a==0 && offered=="" || u.Actions.Any(h=>h.Ids.Count!=1))
                return answer;
            if (active && S.ClauseFactual.IsMatch(line,u.Scan) && !S.ClauseReplace.IsMatch(line,u.Scan))
                return Hold("clause_report","none");
            int nv=u.Verbs.Count, nt=u.Targets.Count;
            if (nv<=1 && nt<=1 && (active || stop && (a>1 || n>1))) return answer;
            if (a==0 && !S.ClauseReplace.IsMatch(line,u.Scan) && !S.ChatDiscourse.IsMatch(line,u.Scan) &&
                (n>1 || answer.Reason=="reported" || answer.Reason=="factual")) return answer;
            if (S.TurnQuoted.IsMatch(line,u.Scan) || S.TurnSuspended.IsMatch(line,u.Scan) ||
                S.TurnConditional.IsMatch(line,u.Scan) || S.CueDefer.IsMatch(line,u.Scan) ||
                S.ChatStillOpen.IsMatch(line,u.Scan) || S.ChatLast.IsMatch(line,u.Scan) ||
                S.PhraseTakeover.IsMatch(line,u.Scan) || glossary.Missing(text,frame) ||
                S.ClausePending.IsMatch(line,u.Scan) || S.ClauseForbidden.IsMatch(line,u.Scan)) return answer;
            bool replace=S.ClauseReplace.IsMatch(line,u.Scan);
            if (answer.Reason=="unrelated" && !replace ||
                (answer.Reason=="reported" || answer.Reason=="factual" || answer.Reason=="mention")
                && (a+n<3 || !replace)) return answer;
            bool keep=a==2 && S.ClausePositiveThenNegative.IsMatch(line,u.Scan);
            bool swap=a==2 && S.ClauseNegativeThenPositive.IsMatch(line,u.Scan);
            if (keep && swap) return stop ? answer : Hold("clause_conflict");
            if (active && (keep || swap))
            {
                var selected=u.Actions[swap ? a-1 : 0];
                if (selected.Ids.Contains(answer.Verb) && (n!=2 ||
                    u.Names[swap ? n-1 : 0].Ids.Contains(answer.TargetId))) return answer;
            }
            bool previous=keep || (a>1 || n>1) && S.ClausePrevious.IsMatch(line,u.Scan);
            bool later=swap || (a>1 || n>1) && S.ClauseLaterSlot.IsMatch(line,u.Scan);
            bool neg=S.ClauseDenied.IsMatch(line,u.Scan);
            if (neg && !previous && !later || previous && later && !active && !S.ClauseNewChoice.IsMatch(line,u.Scan) ||
                stop && !(replace || previous || later)) return answer;
            if (!active && (margin<(edit && replace ? 1.35 : previous || later ? 1.8 : 2.7) ||
                shared && (nt==0 || nt>1) || !replace && !previous && !later && stop)) return answer;
            if (n==0 && !S.ClauseReferent.IsMatch(text)) return answer;
            if (nv>1 && !keep && !swap && Math.Abs(z[4])<1.35 || nt>1 && Math.Abs(z[5])<1.35)
                return active && (previous || later) ? Hold("clause_conflict") : answer;
            int opIndex = nv<=1 || swap || !keep && z[4]>0 ? a-1 : 0;
            string op = a==0 ? offered : u.Actions[opIndex].Ids.First();
            if (op=="" || !HasVerb(op)) return answer;
            Span chosen=null;
            if (n>0)
            {
                if (nt==0) return answer;
                if (nt==1) chosen=u.Names.First(x=>x.Ids.Count==1);
                else chosen=u.Names[z[5]>0 ? n-1 : 0];
                if (chosen.Ids.Count!=1) return answer;
            }
            string id = n>0 ? chosen.Ids.First() : subject;
            if (active)
            {
                if (answer.Verb==op && answer.TargetId==id) return answer;
                if (margin<2.0 || (!previous && !later && !replace)) return Hold("clause_conflict");
            }
            if (chosen!=null) return NamedChoice(chosen,"clause_pair",frame,tick,op);
            foreach (var item in frame.Items)
            {
                if (item.Id!=id || !item.Verbs.Contains(op)) continue;
                var match=live.Ask(item.Label,frame,tick,op);
                if (match.Route=="preview" && match.Verb==op && match.TargetId==id)
                    return new Result(match,"clause_pronoun");
                break;
            }
            return Hold("unconfirmed");
        }
    }
}
