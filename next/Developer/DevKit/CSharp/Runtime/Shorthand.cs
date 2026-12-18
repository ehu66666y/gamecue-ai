using System;
using System.Linq;
using S = LSM.GameAI.Cooperation.SpeechSignals;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        // "The teal one" needs a current category. Its full spelling and
        // the category itself must both occur in the visible item's names.
        // Never take the first item in a list, infer synonyms, or break
        // ties using permissions. IDs come from the frame alone.
        Result Shorthand(Utterance u, string text, TurnContext frame, long tick,
            string offered, string subject)
        {
            if (u.Names.Count>1 || u.Verbs.Count>1 || u.Actions.Any(a=>a.Ids.Count!=1))
                return null;
            bool english=u.Line.Contains(" one");
            var match=(english ? S.ClauseShortEnglish : S.ClauseShortChinese).Match(u.Line);
            if (!match.Success) return null;
            string prefix=match.Groups[1].Value+(english ? " " : "");
            if (glossary.Missing(text,frame))
                return Hold("missing_selection");
            string op=offered;
            foreach (var action in u.Actions)
                if (action.Position<match.Groups[1].Index) op=action.Ids.First();
            if (op=="" || !HasVerb(op) || offered!="" && !HasVerb(offered))
                return Hold("unconfirmed");
            var anchor=u.Names.Count==1 ? u.Names[0] : null;
            bool multiple=anchor!=null && anchor.Ids.Count>1;
            string previous=anchor!=null && !multiple ? anchor.Ids.First() : subject;
            var from=frame.Items.FirstOrDefault(o=>o.Id==previous);
            if (from==null && !multiple) return Hold("wrong_antecedent");
            ObservedItem selected=null;
            string owner=null;
            foreach (var item in frame.Items)
            {
                foreach (var full in item.PublicNames)
                {
                    if (!full.StartsWith(prefix,StringComparison.Ordinal) || full.Length==prefix.Length)
                        continue;
                    string stem=full.Substring(prefix.Length);
                    if (!item.PublicNames.Contains(stem)) continue;
                    if (owner!=null && owner!=item.Id) return Hold("unresolved_replacement");
                    owner=item.Id;
                    if (multiple ? !anchor.Ids.Contains(item.Id) || stem!=anchor.Alias :
                        !from.PublicNames.Contains(stem)) continue;
                    selected=item;
                }
            }
            if (selected==null || !glossary.ConfirmsPrefix(prefix,selected.PublicNames))
                return Hold(u.Actions.Count==0 && u.Names.Count==1 && !u.Collision && offered!="" && Focus.DescriptionOnly.IsMatch(u.Line,u.Scan) ? "unresolved_modifier" : "unresolved_replacement");
            if (!selected.Verbs.Contains(op)) return Hold("not_available");
            var fresh=live.Ask(selected.Label,frame,tick,op);
            if (fresh.Route=="preview" && fresh.Verb==op && fresh.TargetId==selected.Id)
                return new Result(fresh,"qualified_short_form");
            live.Invalidate();
            return Hold("unconfirmed");
        }
    }
}
