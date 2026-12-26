using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        static class SpatialGroup
        {
            static Regex Rule(string expression) =>
                new Regex(expression, RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(20));

            internal static readonly Regex Hint = Rule(@hint@);
            internal static readonly Regex Direction = Rule(@direction@);
            internal static readonly Regex English = Rule(@english@);
            internal static readonly Regex Tagged = Rule(@tagged@);
            internal static readonly Regex Chinese = Rule(@chinese@);
            internal static readonly Regex TaggedChinese = Rule(@zh_tagged@);
            internal static readonly Regex Predicate = Rule(@predicate@);
            internal static readonly Regex Barrier = Rule(@barrier@);
            internal static readonly Regex Conflict = Rule(@conflict@);

            internal static string Singular(string term)
            {
                if (term.EndsWith("ies", StringComparison.Ordinal))
                    return term.Substring(0,term.Length-3) + "y";
                if (term.EndsWith("xes", StringComparison.Ordinal) || term.EndsWith("ches", StringComparison.Ordinal) ||
                    term.EndsWith("shes", StringComparison.Ordinal) || term.EndsWith("sses", StringComparison.Ordinal))
                    return term.Substring(0,term.Length-2);
                return term.Substring(0,term.Length-1);
            }
        }

        Result ReadSpatialGroup(Utterance u, string text, TurnContext frame, long tick, string offered, Result prior)
        {
            if (glossary == null || prior.Route == "cancel" || prior.Reason == "pending_authorization" ||
                prior.Reason == "condition_unverified" || prior.Reason == "unmet_condition" ||
                prior.Reason == "missing_selection" || prior.Reason == "final_withdrawal" ||
                prior.Reason == "not_available" || u.Names.Count == 1 && u.Names[0].Ids.Count <= 1 ||
                u.Actions.Count == 1 && u.Actions[0].Ids.Count != 1) return null;

            string line = u.Line;
            if (u.Actions.Count == 1 && Clause.BackgroundHint.IsMatch(line))
            {
                var aside = Clause.Preface.Match(line);
                if (aside.Success) line = line.Substring(aside.Length);
            }
            var bearing = SpatialGroup.Direction.Match(line);
            if (!bearing.Success || line.IndexOf('\ue003') >= 0) return null;
            string reduced = line.Substring(0,bearing.Index) + '\ue003' + line.Substring(bearing.Index+bearing.Length);
            bool english = line.IndexOf(' ') >= 0, gaze = bearing.Groups["gaze"].Success;
            bool endpoint = bearing.Groups["leftmost"].Success || bearing.Groups["rightmost"].Success;
            if (prior.Route == "preview" && english && !endpoint && SpatialGroup.Conflict.IsMatch(reduced))
                return Hold("unresolved_direction");
            if (SpatialGroup.Barrier.IsMatch(line)) return null;
            if (u.Actions.Count == 1)
            {
                string form = u.Actions[0].Alias;
                if (ToneStop.IsMatch(form) || SpatialGroup.Barrier.IsMatch(form) || SpatialInflected.IsMatch(form))
                    return null;
            }
            string kind;
            bool pair = false, player = false, edge = false, extended = false, predicateClass = false;
            string plural = "";
            bool common = false;
            if (english)
            {
                var en = SpatialGroup.English.Match(reduced);
                if (!en.Success && glossary.HasSpokenClasses)
                {
                    en = SpatialGroup.Tagged.Match(reduced);
                    extended = true;
                }
                if (!en.Success) return null;
                if (line.EndsWith("?", StringComparison.Ordinal) &&
                    (u.Actions.Count == 0 || !line.Contains(" you ") && !line.Contains(" you?")))
                    return prior.Route == "preview" ? Hold("question","none") : null;
                edge = en.Groups["edge"].Success;
                if (edge && !bearing.Groups["left"].Success && !bearing.Groups["right"].Success) return null;
                plural = en.Groups["front"].Value + en.Groups["pair"].Value;
                kind = en.Groups["before"].Value + en.Groups["after"].Value;
                if (kind == "one" || kind == "whatever" || kind == "whichever" || kind == "whoever") kind = "";
                if (plural != "")
                {
                    if (kind != "" || en.Groups["front"].Success && en.Groups["pair"].Success)
                        return Hold("unverified_category");
                    pair = true;
                    kind = SpatialGroup.Singular(plural);
                }
                if (en.Groups["origin"].Success && !(bearing.Groups["near"].Success || bearing.Groups["far"].Success))
                    return null;
                player = en.Groups["origin"].Value == "me";
                common = en.Groups["origin"].Value == "us";
            }
            else
            {
                var zh = SpatialGroup.Chinese.Match(reduced);
                if (!zh.Success && glossary.HasSpokenClasses)
                {
                    zh = SpatialGroup.TaggedChinese.Match(reduced);
                    extended = zh.Success;
                }
                if (zh.Success)
                {
                    pair = extended && zh.Groups["counted"].Success;
                    kind = zh.Groups[pair ? "counted" : "kind"].Value;
                    string mine = zh.Groups["mine"].Value;
                    if (mine != "" && !(mine == "近" && bearing.Groups["far"].Success ||
                        mine == "远" && bearing.Groups["near"].Success)) return Hold("conflicting_distance");
                    if (mine != "" || bearing.Value.EndsWith("处",StringComparison.Ordinal)) pair = true;
                }
                else
                {
                    if (!bearing.Groups["leftmost"].Success && !bearing.Groups["rightmost"].Success) return null;
                    var predicate = SpatialGroup.Predicate.Match(reduced);
                    if (!predicate.Success) return null;
                    predicateClass = true;
                    kind = predicate.Groups["group"].Value;
                }
                common = bearing.Value.Contains("我们");
                player = !common && bearing.Value.Contains("我");
            }
            if (kind == "" && !gaze) return null;
            bool marked = kind == Item.ToString();
            if (marked != (u.Names.Count == 1) || u.Collision && !marked) return null;
            if (marked) kind = u.Names[0].Alias;
            string tag = predicateClass ? "" : glossary.SpokenTag(kind);
            if (english && pair && glossary.HasSpokenClasses)
            {
                string explicitPlural = glossary.SpokenTag(plural);
                if (tag != "" && explicitPlural != "" && explicitPlural != tag) return Hold("unverified_category");
                if (explicitPlural != "") tag = explicitPlural;
            }
            if (extended && tag == "") return null;
            if (marked && tag != "") return Hold("unverified_category");
            string op = u.Actions.Count == 0 ? offered : u.Actions[0].Ids.First();
            if (!HasVerb(op) || offered != "" && offered != op) return Hold("unresolved_operation");

            // Class membership comes only from the observation. The public
            // glossary can disprove a complete group, never add a member.
            var members = new List<ObservedItem>();
            int principal = 0;
            if (tag != "")
            {
                // Rank the whole observed class before checking permissions.
                // A singleton can verify a side or the reticle, never a comparison.
                foreach (var item in frame.Items)
                    if (item.Tags.Contains(tag)) members.Add(item);
                bool absolute = gaze || !edge && (bearing.Groups["left"].Success || bearing.Groups["right"].Success);
                if (members.Count == 0 || pair && members.Count != 2 || !absolute && members.Count < 2)
                    return Hold("unverified_category");
            }
            else if (kind != "")
            {
                string tail = english ? " " + kind : kind;
                string prefix = kind + " of ";
                var names = new List<string>();
                // An exact shared public alias is a host-defined local group.
                // Missing *inferred* members still veto inferred categories.
                bool explicitGroup = marked && glossary.GroupAlias(kind);
                foreach (var item in frame.Items)
                {
                    bool member = marked && u.Names[0].Ids.Contains(item.Id);
                    string label = item.PublicNames[0];
                    if (label == kind || label.EndsWith(tail,StringComparison.Ordinal) ||
                        english && label.StartsWith(prefix,StringComparison.Ordinal)) ++principal;
                    foreach (var alias in item.PublicNames)
                    {
                        names.Add(alias);
                        if (alias == kind || alias.EndsWith(tail,StringComparison.Ordinal) ||
                            english && alias.StartsWith(prefix,StringComparison.Ordinal))
                        {
                            if (!marked) member = true;
                            else if (!member) return Hold("unverified_category");
                        }
                    }
                    if (member) members.Add(item);
                }
                if (!explicitGroup && (!glossary.DirectedHead(kind,names) || english &&
                    glossary.ClassPrefix(kind) && !glossary.ConfirmsPrefix(kind+" ",names)))
                    return Hold("unverified_category");
                if (members.Count == 0 && english && !pair && !marked && ClassGeneric.IsMatch(kind)) return null;
                if (members.Count < 2 || pair && members.Count != 2) return Hold("unverified_category");
            }
            // Keep ineligible peers in the comparison. A missing measurement
            // or an unavailable winner can never promote the next-best item.
            bool left = bearing.Groups["left"].Success || bearing.Groups["leftmost"].Success;
            bool right = bearing.Groups["right"].Success || bearing.Groups["rightmost"].Success;
            bool far = bearing.Groups["far"].Success;
            string id = "";
            double best = double.PositiveInfinity, second = double.PositiveInfinity;
            IReadOnlyList<ObservedItem> scope = kind == "" ? frame.Items : members;
            foreach (var item in scope)
            {
                double cost;
                if (gaze) cost = -item.Alignment;
                else if (left || right)
                {
                    if (!frame.Horizontal.TryGetValue(item.Id,out float x)) return Hold("missing_axis");
                    cost = left ? x : -x;
                }
                else
                {
                    float d = item.Distance;
                    if (player && !frame.PlayerDistances.TryGetValue(item.Id,out d)) return Hold("missing_axis");
                    cost = far ? -d : d;
                }
                if (cost < best) { second = best; best = cost; id = item.Id; }
                else if (cost < second) second = cost;
            }
            if (id == "" || second - best <= (gaze ? 0.00100012 : 0.001) || gaze && best > -0.9f)
                return Hold("ambiguous");
            if (common)
            {
                // "From us" has no unique origin. Both measured viewpoints
                // must independently pick the same unique instance.
                if (!frame.PlayerDistances.TryGetValue(id,out float winner)) return Hold("missing_axis");
                foreach (var item in scope)
                {
                    if (item.Id == id) continue;
                    if (!frame.PlayerDistances.TryGetValue(item.Id,out float d)) return Hold("missing_axis");
                    if ((far ? (double)winner - d : (double)d - winner) <= 0.001)
                        return Hold("viewpoints_disagree");
                }
            }
            // A room-end adjunct can name a broad category only present in
            // incidental aliases. Do not move the end of the room inwards.
            if (tag == "" && endpoint && !marked && principal < 2 && !bearing.Value.Contains("most"))
                foreach (var item in frame.Items)
                    if (item.Id != id && (!frame.Horizontal.TryGetValue(item.Id,out float x) ||
                        (left ? x : -x) - best <= 0.001)) return Hold("unverified_category");
            if (!edge && (bearing.Groups["left"].Success || bearing.Groups["right"].Success))
            {
                if (best >= 0) return Hold("unverified_axis");
                if (second < 0) return Hold("ambiguous");
            }
            if (tag != "") return BindEditPair(op,id,"spatial_tag",text,frame,tick);
            if (prior.Route == "preview" && prior.TargetId == id && prior.Verb == op) return prior;
            return BindEditPair(op,id,"spatial_group",text,frame,tick);
        }
    }
}
