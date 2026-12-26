using System;
using System.Linq;

namespace LSM.GameAI.Cooperation
{
    public sealed partial class SpeechReader
    {
        static class Clause
        {
// PATTERNS
        }

// REPAIRS

        // "A ... actually the B one". Both the shared noun and the
        // distinguishing prefix have to be attested by the application.
        string ResolveChineseEllipsis(TurnContext frame, string from, string prefix)
        {
            var original = frame.Items.FirstOrDefault(item => item.Id == from);
            if (original == null) return "";
            string owner = "";
            ObservedItem chosen = null;
            foreach (var item in frame.Items)
            {
                foreach (string entry in item.PublicNames)
                {
                    if (!entry.StartsWith(prefix, StringComparison.Ordinal)) continue;
                    if (item.Id == from || owner != "" && owner != item.Id) return "";
                    owner = item.Id;
                    string noun = entry.Substring(prefix.Length);
                    if (noun.Length > 0 && item.PublicNames.Contains(noun) && original.PublicNames.Contains(noun))
                        chosen = item;
                }
            }
            return chosen != null && glossary.ConfirmsPrefix(prefix, chosen.PublicNames) ? chosen.Id : "";
        }

        // A nominal reference such as "the duration of" can continue the
        // operation only if every occurrence in the vocabulary agrees.
        bool OperationContains(string op, string nominal)
        {
            string word = " " + nominal + " ";
            bool found = false;
            foreach (var row in vocabulary)
            {
                if (!(" " + row.alias + " ").Contains(word)) continue;
                if (row.role != Verb || row.key != op) return false;
                found = true;
            }
            return found;
        }

        // A split verb can contain a noun that is itself a different
        // instruction. Prefer complete registered forms; never execute a
        // nested alias in isolation. Do not guess an unregistered particle.
        string ResolveParticle(string verb, string noun, string tail)
        {
            string full = verb + " the " + noun;
            string direct = full + " " + tail;
            string shortForm = verb + " " + noun + " " + tail;
            string moved = verb + " " + tail + " the " + noun;
            string op = "";
            bool exact = false;
            foreach (var row in vocabulary)
            {
                if (row.alias != direct && row.alias != moved && row.alias != shortForm && row.alias != full)
                    continue;
                if (row.role != Verb || op != "" && row.key != op || ToneStop.IsMatch(row.alias)) return "";
                op = row.key;
                if (row.alias != full) exact = true;
            }
            if (exact) return op;
            if (op == "") return "";
            string ending = " " + noun + " " + tail;
            foreach (var row in vocabulary)
                if (row.role == Verb && row.key == op && row.alias.EndsWith(ending, StringComparison.Ordinal))
                    return op;
            return "";
        }

        // An object can interrupt a registered verb phrase. Require a
        // unique action for both the verb and any remaining complement.
        string ResolveSplit(string start, string middle, string end)
        {
            string op = "", qualifier = "";
            bool whole = false;
            string predicate = start + " " + middle;
            string pronominal = start + " it " + middle;
            foreach (var row in vocabulary)
            {
                if (row.role != Verb) continue;
                bool exact = row.alias == predicate + end || row.alias == pronominal + end;
                if (start == "get")
                    exact |= (middle == "some" || middle == "a" || middle == "an") && end != "" &&
                             row.alias == "give it " + middle + end ||
                             middle == "awake" && end == "" && row.alias == "awaken";
                if (exact || row.alias == predicate || row.alias == pronominal)
                {
                    if (op != "" && op != row.key || ToneStop.IsMatch(row.alias)) return "";
                    op = row.key;
                    whole |= exact;
                }
                if (end != "" && row.alias.EndsWith(end,StringComparison.Ordinal))
                {
                    if (qualifier != "" && qualifier != row.key) return "";
                    qualifier = row.key;
                }
            }
            return whole || qualifier == op ? op : "";
        }

        Result ScopedAxis(int axis, string op, string kind, string text, TurnContext frame, long tick)
        {
            if (op.Length == 0 || glossary.Missing(text,frame)) return Hold("missing_selection");
            var hit = live.Ask(Queries[axis],frame,tick,op);
            if (hit.Route != "preview" || hit.Verb != op || hit.Reason != Reasons[axis])
                return Hold("unresolved_direction");
            if (kind != "")
            {
                var item = frame.Items.FirstOrDefault(it => it.Id == hit.TargetId);
                if (item == null || !item.PublicNames.Any(name => name == kind ||
                        name.EndsWith(" "+kind,StringComparison.Ordinal))) return Hold("unverified_category");
            }
            return new Result(hit,"qualified_direction");
        }

        Result Complement(Utterance u, string text, TurnContext frame, long tick, string offered)
        {
            int n = u.Names.Count, a = u.Actions.Count;
            string line = u.Line;
            if (n == 1 && a <= 1)
            {
                if (a == 1)
                {
                    var span = u.Actions[0];
                    line = line.Substring(0,span.Position) + span.Alias + line.Substring(span.Position+1);
                }
                var split = Clause.Split.Match(line);
                string op = "";
                if (split.Success)
                    op = ResolveSplit(split.Groups[1].Value,split.Groups[2].Value,split.Groups[3].Value);
                else
                {
                    var join = Clause.Join.Match(line);
                    if (!join.Success) return null;
                    string term = join.Groups[1].Value + join.Groups[2].Value;
                    foreach (var row in vocabulary)
                    {
                        if (row.alias != term) continue;
                        if (row.role != Verb || op != "" && row.key != op || ToneStop.IsMatch(term))
                            return Hold("conflicting_expression");
                        op = row.key;
                    }
                }
                if (op != "" && (a == 0 || u.Verbs.Contains(op)))
                    return BindEditPair(op,u.Names[0].Ids.First(),"separated_expression",text,frame,tick);
            }
            if (n != 0 || a > 1 || a == 0 && offered == "") return null;
            string verb = a == 0 ? offered : u.Actions[0].Ids.First();
            if (a > 0)
            {
                var kind = Clause.OpAxis.Match(line);
                if (kind.Success) return ScopedAxis(6,verb,kind.Groups[1].Value,text,frame,tick);
            }
            else
            {
                if (Clause.PointAxis.IsMatch(line)) return ScopedAxis(6,verb,"",text,frame,tick);
                var side = Clause.SideAxis.Match(line);
                if (side.Success) return ScopedAxis(side.Groups[1].Value == "left" ? 0 : 1,verb,"",text,frame,tick);
            }
            var relative = Clause.DirectAxis.Match(line);
            if (!relative.Success) return null;
            string first = relative.Groups[1].Value;
            if (first != "" && first[0] != Verb && first != "找" && first != "选" && first != "挑")
            {
                if (a != 0 || "别不莫勿甭等停取消禁没未".Contains(first)) return null;
                bool match = false;
                foreach (var row in vocabulary)
                    if (row.alias.StartsWith(first,StringComparison.Ordinal))
                    {
                        if (row.role != Verb || row.key != offered) return null;
                        match = true;
                    }
                if (!match) return null;
            }
            int direction = (relative.Groups[2].Value == "你" ? 2 : 4) +
                            (relative.Groups[3].Value == "近" ? 0 : 1);
            return ScopedAxis(direction,verb,"",text,frame,tick);
        }

        // A class name may be ambiguous even when a later modifier is
        // exact. The full form has to occur both in the visible group
        // and in the public vocabulary, with no conflicting prefix owner.
        string ResolveSubtype(TurnContext frame, Span group, string modifier)
        {
            string prefix = modifier + " ";
            string full = prefix + group.Alias;
            string id = "";
            foreach (var item in frame.Items)
            {
                if (!item.PublicNames.Contains(full)) continue;
                if (id != "" || !group.Ids.Contains(item.Id) ||
                    !glossary.ConfirmsPrefix(prefix,item.PublicNames)) return "";
                id = item.Id;
            }
            return id;
        }

        // Reading a fresh correction cannot release a denied target. Check
        // the final, masked spans even when the optional glossary is absent.
        // Rebuild just the affirmative phrase. A registered verb mentioned
        // exclusively under negation must not be used as a fallback.
        Result GuardPredicate(Utterance u, string text, TurnContext frame, long tick, Result reply)
        {
            var cut = Clause.ModeVeto.Match(u.Line);
            bool vetoOnly = !cut.Success || u.Names.Count == 0;
            if (vetoOnly && !Clause.ModeBlock.IsMatch(u.Line)) return null;
            if (Clause.ModeQuestion.IsMatch(u.Line)) return Hold("information","none");
            if (vetoOnly) return reply.Route == "preview" ? Hold("denied_predicate","cancel") : reply;
            if (reply.Route == "none" && (reply.Reason == "reported" || reply.Reason == "observed"))
                return reply;
            if (u.Collision || u.Names.Count != 1 || u.Actions.Count > 2 ||
                u.Names[0].Position >= cut.Index || reply.Reason == "condition_unverified")
                return Hold("denied_predicate","cancel");
            var stem = u.Line.Substring(0,cut.Index);
            string op = "";
            if (u.Actions.Count == 2 && Clause.ModeDirect.IsMatch(stem))
                op = u.Actions[0].Ids.First();
            else
            {
                if (u.Actions.Count == 2)
                {
                    var token = u.Actions[0];
                    stem = stem.Substring(0,token.Position) + token.Alias + stem.Substring(token.Position+1);
                }
                var positive = Clause.ModeSplit.Match(stem);
                if (positive.Success)
                    op = ResolveSplit(positive.Groups[1].Value,positive.Groups[2].Value,"");
                if (u.Actions.Count == 2 && !u.Actions[0].Ids.Contains(op)) op = "";
            }
            if (op == "" || u.Actions.Last().Ids.Contains(op))
                return Hold("denied_predicate","cancel");
            return BindEditPair(op,u.Names[0].Ids.First(),"positive_predicate",text,frame,tick);
        }

        Result OperandGuard(string text, TurnContext frame, long tick, string offered,
            Result reply, ref Utterance parsed)
        {
            var u = parsed ?? (parsed = Mark(text,frame));
            if (u.Names.Count == 0 && u.Actions.Count == 0) return null;
            var line = u.Line;
            if (u.Names.Count == 2 && u.Actions.Count == 2 && !u.Collision &&
                u.Verbs.Count == 2 && Clause.FreshPair.IsMatch(line))
                return BindEditPair(u.Actions[1].Ids.First(),u.Names[1].Ids.First(),"replacement_instruction",text,frame,tick);
            if (Clause.Exception.IsMatch(line))
                return Hold("excluded_operand");
            if (Clause.DeclinedEdit.IsMatch(line))
                return Hold("declined_correction","cancel");
            if (u.Names.Count == 2 && u.Actions.Count <= 2 && Clause.AffirmedOnly.IsMatch(line))
            {
                if (u.Collision || u.Targets.Count != 2) return Hold("conflicting_operand","cancel");
                var op = u.Actions.Count == 0 ? offered : u.Actions[0].Ids.First();
                var keep = u.Names[0].Ids.First();
                if (reply.Route == "preview" && reply.TargetId == keep && reply.Verb == op) return reply;
                if (string.IsNullOrEmpty(op) || (glossary == null && u.Actions.Count == 0) ||
                    reply.Reason == "condition_unverified")
                    return Hold("unresolved_contrast");
                return BindEditPair(op,keep,"positive_operand",text,frame,tick);
            }
            var denial = Clause.Refusal.Match(line);
            if (denial.Success)
            {
                if (reply.Route == "none" && (reply.Reason == "reported" || reply.Reason == "observed") &&
                    (u.Actions.Count != 0 || line.Contains("问"))) return reply;
                // A separate affirmative may already be fully grounded.
                // Preserve only a different, literally mentioned target
                // outside the rejected span. A joint veto covers both.
                if (!u.Collision && u.Names.Count >= 2 && reply.Route == "preview" &&
                    u.Names.Last().Position >= denial.Index && !u.Names.Last().Ids.Contains(reply.TargetId) &&
                    u.Names.Any(hit => hit.Position < denial.Index && hit.Ids.Contains(reply.TargetId)) &&
                    !Clause.JointDenial.IsMatch(line)) return reply;
                // Never carry an inferred verb/subject into a veto.
                if (u.Names.Count == 0 && !u.Collision && u.Actions.Count == 2 && u.Verbs.Count == 2 &&
                    reply.Route == "preview" && u.Actions[0].Ids.Contains(reply.Verb) && Clause.RetainedOp.IsMatch(line))
                    return reply;
                return Hold("rejected_operand","cancel");
            }
            return null;
        }

        Result ReadScope(string text, TurnContext frame, long tick, string offered, string subject,
            Result reply, ref Utterance parsed)
        {
            var u = parsed ?? (parsed = Mark(text,frame));
            string line = u.Line;
            int n = u.Names.Count, a = u.Actions.Count;
            if (Clause.Narrated.IsMatch(line)) return Hold("quotation","none");
            if (Clause.Retract.IsMatch(line)) return Hold("spoken_retraction","cancel");
            if (a > 0 && Clause.Future.IsMatch(line))
                return reply.Route == "cancel" ? reply : Hold("unmet_condition");
            if (n > 0 && Clause.Reported.IsMatch(line))
                return Hold("observed_event","none");
            var exchange = Exchange(u,text,frame,tick,offered,subject,reply);
            if (exchange != null) return exchange;
            if (n > 0 && Clause.Confusable.IsMatch(line))
            {
                if (a == 1 && n == 2 && !u.Collision && u.Targets.Count == 2 && Clause.Exclude.IsMatch(line))
                    return BindEditPair(u.Actions[0].Ids.First(), u.Names[0].Ids.First(),
                        "positive_operand",text,frame,tick);
                if (n < 2 || reply.Route == "preview" &&
                    (u.Names[n-1].Ids.Contains(reply.TargetId) || u.Names[0].Ids.Count != 1 ||
                     !u.Names[0].Ids.Contains(reply.TargetId))) return Hold("unresolved_contrast");
            }
            if (n == 0 && subject.Length > 0 && text.IndexOf(' ') >= 0)
            {
                var pair = Clause.Particle.Match(text);
                if (pair.Success)
                {
                    var op = ResolveParticle(pair.Groups[1].Value,pair.Groups[2].Value,pair.Groups[3].Value);
                    if (op == "" || u.Collision) return Hold("unresolved_particle");
                    return BindEditPair(op,subject,"principal_verb",text,frame,tick);
                }
            }
            if (n == 1 && a <= 1)
            {
                var en = Clause.AltEn.Match(line);
                var zh = en.Success ? null : Clause.AltZh.Match(line);
                if (en.Success || zh.Success)
                {
                    if (u.Collision) return Hold("ambiguous_alternative");
                    string op = a > 0 ? u.Actions[0].Ids.First() : offered;
                    if (op == "" || en.Groups[1].Success && !OperationContains(op,en.Groups[1].Value))
                        return Hold("unresolved_operation");
                    string from = u.Names[0].Ids.First();
                    string id = en.Success ? RebaseOne(frame,from,en.Groups[2].Value,null) :
                        ResolveChineseEllipsis(frame,from,zh.Groups[1].Value+zh.Groups[2].Value);
                    return id == "" ? Hold("incomplete_alternative") :
                        BindEditPair(op,id,"qualified_alternative",text,frame,tick);
                }
            }
            if (a > 0 && Clause.Uncertain.IsMatch(line) && (u.Collision || n == 0 || line.Contains("“")))
                return Hold("description_needs_selection");
            if (n == 1 && a == 0 && offered != "")
            {
                var subtype = Clause.Subtype.Match(line);
                if (subtype.Success)
                {
                    string selected = ResolveSubtype(frame,u.Names[0],subtype.Groups[1].Value);
                    return selected == "" ? Hold("unobserved_subtype") :
                        BindEditPair(offered,selected,"qualified_subtype",text,frame,tick);
                }
            }
            if (reply.Route == "preview" || u.Collision || a > 2 || n > 2 ||
                reply.Reason == "final_withdrawal" || reply.Reason == "withdrawn_tail" ||
                reply.Reason == "last_sentence" || reply.Reason == "group_withdrawal" ||
                reply.Reason == "closing_withdrawal" || reply.Reason == "pending_authorization" ||
                reply.Reason == "unavailable" || reply.Reason == "not_available" ||
                reply.Reason == "unseen_landmark" || reply.Reason == "missing_selection" ||
                reply.Reason == "condition_unverified") return null;

            if (n == 1 && line.IndexOf(' ') >= 0)
            {
                var filled = ReadSlots(u,text,frame,tick);
                if (filled != null) return filled;
            }

            // Resolve the entire request before substituting a subject from
            // history. An operation or name in a separate caution cannot
            // silently supply a missing slot.
            string reason = "";
            if (n == 1 && a > 0)
            {
                if (a == 2 && u.Verbs.Count == 1 && (Clause.Interrupted.IsMatch(line) ||
                    Clause.Resume.IsMatch(line))) reason = "restated_request";
                else if (u.Verbs.Count == 1 && Clause.Title.IsMatch(line)) reason = "named_title";
                else if (a == 1 && Clause.Purpose.IsMatch(line)) reason = "request_with_reason";
                else if (a == 1 && Clause.Explicit.IsMatch(line)) reason = "explicit_alternative";
                else if (a == 2 && Clause.NewOp.IsMatch(line)) reason = "revised_predicate";
                else if (a == 2 && Clause.Attribute.IsMatch(line)) reason = "modified_object";
            }
            else if (n == 1 && a == 0 && line.IndexOf(' ') >= 0 && Clause.Supplement.IsMatch(line))
            {
                var tail = Clause.Supplement.Match(line).Groups[1].Value;
                string op = RebaseForm("put"," "+tail,false,"");
                if (op != "") return BindEditPair(op,u.Names[0].Ids.First(),"registered_destination",text,frame,tick);
                return Hold("unresolved_destination");
            }
            else if (n == 1 && offered.Length > 0)
            {
                if (subject.Length > 0 && Clause.Redirect.IsMatch(line)) reason = "revised_topic";
                else if ((Clause.Precaution.IsMatch(line) || Clause.Part.IsMatch(line)) &&
                    Supported(u,offered,subject)) reason = "qualified_choice";
            }
            else if (n == 2 && a > 0 && Clause.Corrected.IsMatch(line)) reason = "amended_reference";
            else if (n == 0 && a == 2 && subject.Length > 0 && u.Verbs.Count == 2 &&
                u.Actions[0].Ids.Contains(offered) && Clause.SwitchOp.IsMatch(line)) reason = "changed_operation";
            else if (n == 0 && a == 1 && subject.Length > 0 && Clause.Topic.IsMatch(line))
                reason = "retained_topic";
            if (reason != "")
            {
                var verb = a == 0 ? offered : u.Actions[a-1].Ids.First();
                var item = n == 0 ? subject : u.Names[n-1].Ids.First();
                return BindEditPair(verb,item,reason,text,frame,tick);
            }
            return Complement(u,text,frame,tick,offered);
        }
    }
}
