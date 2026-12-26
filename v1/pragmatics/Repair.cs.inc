        // A class can disqualify a stale subject, but it can never identify a
        // new target. In particular, removing the other option is not proof.
        bool RecognizedClass(TurnContext frame, string kind, bool english)
        {
            string suffix = english ? " " + kind : kind;
            string singular = english && kind.Length > 3 && kind.EndsWith("s",StringComparison.Ordinal)
                ? kind.Substring(0,kind.Length-1) : kind;
            foreach (var item in frame.Items)
            foreach (var term in item.PublicNames)
                if (term == kind || term.EndsWith(suffix,StringComparison.Ordinal) ||
                    singular != kind && (term == singular || term.EndsWith(" "+singular,StringComparison.Ordinal)))
                    return true;
            return false;
        }

        // A disavowal removes the previous noun. Reopen a choice only
        // when a fresh discriminant and a common head are both witnessed.
        string CorrectedNoun(TurnContext frame, string from, string kind, string with, string prefix)
        {
            var original = frame.Items.FirstOrDefault(item => item.Id == from);
            if (original == null || glossary == null) return "";
            bool relative = with.Length != 0;
            string space = !relative && prefix.Length != 0 && prefix[0] >= 0x3400 ? "" : " ";
            string head = relative ? kind + " with " : prefix + space;
            if (relative && !original.PublicNames.Any(name =>
                name == kind || name.EndsWith(" "+kind,StringComparison.Ordinal))) return "";
            ObservedItem selected = null;
            foreach (var item in frame.Items)
            foreach (var term in item.PublicNames)
            {
                if (!term.StartsWith(head,StringComparison.Ordinal)) continue;
                if (relative)
                {
                    string tail = term.Substring(head.Length);
                    if (tail != with && tail != "the "+with && tail != "a "+with && tail != "an "+with) continue;
                }
                else
                {
                    string noun = term.Substring(head.Length);
                    if (noun == "" || !original.PublicNames.Any(name =>
                        name == noun || name.EndsWith(space+noun,StringComparison.Ordinal))) continue;
                }
                if (item.Id == from || selected != null && selected.Id != item.Id) return "";
                selected = item;
            }
            if (selected == null) return "";
            if (!relative) return glossary.ConfirmsPrefix(head,selected.PublicNames) ? selected.Id : "";
            foreach (string article in new[] { "", "the ", "a ", "an " })
            {
                string full = head + article + with;
                if (selected.PublicNames.Contains(full) && glossary.ConfirmsPrefix(full,selected.PublicNames))
                    return selected.Id;
            }
            return "";
        }

        Result Reconsider(string text, TurnContext frame, long tick, string offered, string subject,
            Result reply, ref Utterance parsed)
        {
            var u = parsed ?? (parsed = Mark(text,frame));
            string line = u.Line;
            int n = u.Names.Count, a = u.Actions.Count;
            if (n > 0 && a > 0 && Clause.PastZh.IsMatch(line)) return Hold("recalled_event","none");
            if (a > 0 && Clause.Postponement.IsMatch(line))
            {
                if (n == 1 && a == 2 && !u.Collision && u.Verbs.Count == 2 && Clause.PresentFirst.IsMatch(line))
                {
                    if (glossary == null && reply.Route != "preview") return Hold("deferred_action");
                    return BindEditPair(u.Actions[0].Ids.First(),u.Names[0].Ids.First(),"present_instruction",text,frame,tick);
                }
                if (reply.Route == "preview" && u.Actions[a-1].Ids.Contains(reply.Verb))
                    return Hold("deferred_action");
            }
            if (n > 0 && line.Contains("wrong ") && Clause.Disavow.IsMatch(line))
            {
                var choice = Clause.DisavowChoice.Match(line);
                if (!u.Collision && n == 1 && choice.Success && a <= 1 &&
                    (a == 0 || choice.Groups[2].Success))
                {
                    string op = a == 0 ? offered : u.Actions[0].Ids.First();
                    if (op != "")
                    {
                        var id = CorrectedNoun(frame,u.Names[0].Ids.First(),choice.Groups[1].Value,
                            choice.Groups[3].Value,choice.Groups[4].Value);
                        if (id != "") return BindEditPair(op,id,"corrected_reference",text,frame,tick);
                    }
                }
                if (n == 1 && reply.Route != "cancel" || reply.Route == "preview" && u.Names[0].Ids.Contains(reply.TargetId))
                    return Hold("disavowed_reference");
            }
            if (n == 0)
            {
                var group = Clause.NewClassZh.Match(line);
                if (!group.Success && offered != "") group = Clause.ClassChoiceZh.Match(line);
                if (group.Success && RecognizedClass(frame,group.Groups[1].Value,false))
                    return Hold("class_needs_member");
            }
            if ((n == 0 || n == 1 && line.Contains("one of ")) && line.Contains(" "))
            {
                var group = Clause.NewClassEn.Match(line);
                if (group.Success && RecognizedClass(frame,group.Groups[1].Value,true))
                    return Hold("class_needs_member");
            }
            return null;
        }
