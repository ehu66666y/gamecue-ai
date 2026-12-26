        // A single trait, two different owners, or unrelated traits sharing
        // one operation do not establish a capability. Never read its key as text.
        static readonly System.Collections.Generic.Dictionary<string,int> OutcomeAliases =
            new System.Collections.Generic.Dictionary<string,int>(StringComparer.Ordinal)
            {
// ALIASES
            };

        string OutcomeOwner(int pair)
        {
            string owner = "";
            int found = 0;
            foreach (var row in vocabulary)
            {
                if (!OutcomeAliases.TryGetValue(row.alias, out int bit) || (bit & pair) == 0) continue;
                if (row.role != Verb || owner != "" && row.key != owner) return "";
                owner = row.key;
                found |= bit;
            }
            if (found != pair) return "";
            foreach (var row in vocabulary)
                if (row.role == Verb && row.key == owner &&
                    OutcomeAliases.TryGetValue(row.alias, out int bit) && (bit & pair) == 0) return "";
            return owner;
        }

        Result OutcomeRequest(Utterance u, string text, TurnContext frame, long tick, Result reply, bool waiting)
        {
            if (u.Collision || u.Targets.Count != 1 || u.Names.Count == 0 || u.Names.Count > 2 ||
                u.Line.IndexOf('\0') >= 0 || u.Actions.Count > 1 || u.Names.Any(n => ToneStop.IsMatch(n.Alias)) ||
                reply.Reason == "not_available" || reply.Reason == "unavailable" || reply.Reason == "alias_collision" ||
                reply.Reason == "missing_selection" || reply.Reason == "condition_unverified" ||
                reply.Reason == "pending_authorization") return null;
            string line = u.Line;
            int pair;
            if (u.Actions.Count != 0)
            {
                if (waiting || u.Verbs.Count != 1 || !Clause.OutcomeOppose.IsMatch(line) ||
                    OutcomeOwner($alone) != u.Verbs.First()) return null;
                pair = $quiet;
            }
            else if (Clause.OutcomeDuration.IsMatch(line)) pair = $cycle;
            else if (waiting) return null;
            else if (Clause.OutcomeCycle.IsMatch(line)) pair = $cycle;
            else if (Clause.OutcomeBack.IsMatch(line)) pair = $back;
            else if (Clause.OutcomeQuiet.IsMatch(line)) pair = $quiet;
            else if (Clause.OutcomeAlone.IsMatch(line)) pair = $alone;
            else return null;
            var verb = OutcomeOwner(pair);
            if (verb.Length == 0) return reply.Route == "preview" ? Hold("uncertain_capability") : null;
            var target = u.Targets.First();
            if (reply.Route == "preview")
                return reply.Verb == verb && reply.TargetId == target ? reply : Hold("conflicting_operation");
            return BindEditPair(verb,target,"requested_outcome",text,frame,tick);
        }
