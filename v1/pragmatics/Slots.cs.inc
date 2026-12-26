        Result ReadSlots(Utterance u, string text, TurnContext frame, long tick)
        {
            string sentence = u.Line;
            if (u.Actions.Count == 1 && Clause.Invitation.IsMatch(sentence))
                return BindEditPair(u.Actions[0].Ids.First(),u.Names[0].Ids.First(),"nominal_request",text,frame,tick);
            if (!Clause.Valence.IsMatch(text)) return null;
            // Restore only registered predicate spans, never object names.
            for (int i = u.Actions.Count - 1; i >= 0; --i)
            {
                var hit = u.Actions[i];
                sentence = sentence.Substring(0,hit.Position) + hit.Alias + sentence.Substring(hit.Position+1);
            }
            System.Text.RegularExpressions.Match slot;
            string[] stems;
// GENERATED
            else return null;
            if (Clause.ValenceBlock.IsMatch(sentence)) return Hold("qualified_slot");
            string phrase = slot.Groups[1].Value;
            var forms = new System.Collections.Generic.HashSet<string>(StringComparer.Ordinal);
            foreach (string stem in stems) forms.Add(stem.Replace("%",phrase));
            string op = "";
            foreach (var row in vocabulary)
            {
                if (!forms.Contains(row.alias)) continue;
                if (row.role != Verb || op != "" && row.key != op || ToneStop.IsMatch(row.alias))
                    return Hold("conflicting_slot");
                op = row.key;
            }
            if (op == "") return null;
            if (u.Verbs.Any(v => v != op)) return Hold("conflicting_slot");
            return BindEditPair(op,u.Names[0].Ids.First(),"reordered_request",text,frame,tick);
        }
