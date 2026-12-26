        static bool Unqualified(System.Text.RegularExpressions.Match match)
        {
            if (!match.Success) return false;
            for (int i=1; i<match.Groups.Count; ++i)
                if (match.Groups[i].Success && Clause.UnsafeAside.IsMatch(match.Groups[i].Value)) return false;
            return true;
        }

        // Match the *whole* utterance before using the live offer. Unregistered
        // nouns, unresolved landmarks and missing operands keep their veto.
        Result Exchange(Utterance u, string text, TurnContext frame, long tick, string offered, string subject, Result reply)
        {
            if (reply.Route == "preview" || text.Length > 128) return null;
            int n = u.Names.Count, a = u.Actions.Count;
            string line = u.Line;
            if (n <= 1 && a <= 1 && Clause.ObservedHabit.IsMatch(line)) return Hold("background_event","none");
            if ((offered != "" || a > 0) && Clause.Ambivalent.IsMatch(line))
                return Hold("unresolved_qualifier");
            if (u.Collision || n > 2 || a > 2 || reply.Reason == "condition_unverified" ||
                reply.Reason == "pending_authorization" || reply.Reason == "unavailable" ||
                reply.Reason == "not_available" || reply.Reason == "unseen_landmark" ||
                reply.Reason == "missing_selection" || reply.Reason == "group_withdrawal" ||
                reply.Reason == "withdrawn_tail" || reply.Reason == "closing_withdrawal" ||
                reply.Reason == "final_withdrawal" || reply.Reason == "last_sentence") return null;
            string target = "", verb = "";
            if (a == 0 && offered != "")
            {
                if (n == 1)
                {
                    if (!Clause.ReplaceName.IsMatch(line) &&
                        !(Unqualified(Clause.SpokenSelection.Match(line)) && Supported(u,offered,subject)) &&
                        !(subject != "" && Unqualified(Clause.PossessiveSwitch.Match(line)) &&
                        vocabulary.Any(v => v.role == Verb && v.key == offered && Clause.AttachedAction.IsMatch(v.alias))))
                        return null;
                    target = u.Names[0].Ids.First();
                }
                else if (n == 2 && u.Targets.Count == 2 && Clause.RejectedName.IsMatch(line))
                    target = u.Names[1].Ids.First();
                else if (n == 0 && subject != "")
                {
                    var hint = Clause.PrefixNameEn.Match(line);
                    if (!hint.Success) hint = Clause.PrefixNameZh.Match(line);
                    if (!hint.Success || !Unqualified(hint)) return null;
                    target = CorrectedNoun(frame,subject,"","",hint.Groups[1].Value);
                    if (target == "") return Hold("unresolved_alternative");
                }
                verb = offered;
            }
            else if (a == 1 && n == 1 && Unqualified(Clause.ExplicitInstruction.Match(line)))
            {
                target = u.Names[0].Ids.First();
                verb = u.Actions[0].Ids.First();
            }
            else if (a == 2 && n == 1 &&
                     (u.Verbs.Count == 2 && Clause.ContrastOperation.IsMatch(line) ||
                      u.Verbs.Count == 1 && Clause.PreparatoryTool.IsMatch(line)))
            {
                target = u.Names[0].Ids.First();
                verb = u.Actions[1].Ids.First();
            }
            else if (n == 0 && a > 0 && subject != "" && offered != "" &&
                     (a == 1 || u.Actions[0].Ids.Contains(offered)) &&
                     Unqualified(Clause.RenewedRequest.Match(line)))
            {
                target = subject;
                verb = u.Actions[a-1].Ids.First();
            }
            if (target == "" || verb == "") return null;
            foreach (var action in u.Actions)
                if (ToneStop.IsMatch(action.Alias)) return Hold("unverified_expression");
            return BindEditPair(verb,target,"conversational_repair",text,frame,tick);
        }
