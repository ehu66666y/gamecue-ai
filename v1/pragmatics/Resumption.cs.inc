        // The active slot is a reference, never a grant. BindEditPair
        // checks the chosen operation and object against this observation.
        Result ResumeRequest(Utterance u, string text, TurnContext frame, long tick,
            string offered, string subject, Result reply)
        {
            if (glossary == null || u.Collision || u.Line.IndexOf('\0') >= 0 ||
                reply.Reason == "condition_unverified" || reply.Reason == "pending_authorization" ||
                reply.Reason == "not_available" || reply.Reason == "unavailable" ||
                reply.Reason == "missing_selection" || reply.Reason == "alias_collision") return null;
            int n = u.Names.Count, a = u.Actions.Count;
            bool livePair = subject != "" && offered != "";
            if (n > 1 || a > 2 || n == 0 && !livePair) return null;
            var line = u.Line;
            if (n == 0 && a == 2)
            {
                int old;
                if (Clause.OperatorShift.IsMatch(line)) old = 0;
                else if (Clause.DeferPriorOperator.IsMatch(line)) old = 1;
                else return null;
                if (u.Verbs.Count != 2 || !u.Actions[old].Ids.Contains(offered) ||
                    u.Actions.Any(t => ToneStop.IsMatch(t.Alias))) return Hold("conflicting_revision");
                return BindEditPair(u.Actions[1-old].Ids.First(),subject,"replace_operator",text,frame,tick);
            }
            if (n == 0 && a == 1 && Clause.StateRevision.IsMatch(line))
            {
                if (u.Verbs.Contains(offered) || ToneStop.IsMatch(u.Actions[0].Alias)) return Hold("conflicting_revision");
                return BindEditPair(u.Verbs.First(),subject,"updated_request",text,frame,tick);
            }
            if (a == 0)
            {
                if (n == 1 && livePair)
                {
                    var repeat = Clause.UnitReuse.Match(line);
                    if (repeat.Success)
                    {
                        string unit = repeat.Groups[1].Value;
                        if (!vocabulary.Any(row => row.role == Verb && row.key == offered && row.alias.Contains(unit)))
                            return Hold("unverified_unit");
                        return BindEditPair(offered,u.Targets.First(),"continued_unit",text,frame,tick);
                    }
                }
                var parts = Clause.SplitHan.Match(line);
                if (!parts.Success) return null;
                var item = n == 0 ? subject : u.Targets.First();
                var kind = parts.Groups[1].Value;
                if (kind != "" && !frame.Items.Any(x => x.Id == item &&
                    x.PublicNames.Any(name => name.EndsWith(kind,StringComparison.Ordinal)))) return Hold("unverified_category");
                var action = parts.Groups[2].Value + parts.Groups[3].Value;
                if (ToneStop.IsMatch(action)) return null;
                string id = "";
                foreach (var row in vocabulary)
                {
                    if (row.alias != action) continue;
                    if (row.role != Verb || id != "" && id != row.key) return Hold("ambiguous_action");
                    id = row.key;
                }
                if (id == "") return null;
                return BindEditPair(id,item,"interrupted_action",text,frame,tick);
            }
            if (a != 1 || n != 1 || ToneStop.IsMatch(u.Actions[0].Alias)) return null;
            var verb = u.Verbs.First();
            var excluded = Clause.ForbidOther.Match(line);
            if (excluded.Success)
            {
                var partial = excluded.Groups[3].Value;
                var deny = excluded.Groups[1].Value + excluded.Groups[2].Value + excluded.Groups[4].Value;
                if (Clause.GlobalVeto.IsMatch(deny) || (partial != "" && (!partial.StartsWith(deny,StringComparison.Ordinal) ||
                    !vocabulary.Any(t => t.role == Verb && t.alias.StartsWith(partial,StringComparison.Ordinal)))) ||
                    vocabulary.Any(t => t.role == Verb && t.key == verb &&
                        (t.alias.StartsWith(deny,StringComparison.Ordinal) || deny.Contains(t.alias))))
                    return Hold("contradictory_request","cancel");
                return BindEditPair(verb,u.Targets.First(),"alternative_action",text,frame,tick);
            }
            var mode = Clause.PrescribedMode.Match(line);
            if (!mode.Success) return null;
            var suffix = " " + mode.Groups[1].Value + " " + u.Actions[0].Alias;
            bool supported = false;
            foreach (var row in vocabulary)
            {
                if (!row.alias.EndsWith(suffix,StringComparison.Ordinal)) continue;
                if (row.role != Verb || row.key != verb) return Hold("ambiguous_mode");
                supported = true;
            }
            return supported ? BindEditPair(verb,u.Targets.First(),"registered_mode",text,frame,tick) : null;
        }
