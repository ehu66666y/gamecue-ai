        // The port supplies a subject only while a matching, unexpired
        // dialogue is being edited. An offered verb alone is not consent.
        Result ChangeChoice(Utterance u, string text, TurnContext frame, long tick,
            string offered, string subject, Result reply)
        {
            var line = u.Line;
            int a = u.Actions.Count, n = u.Names.Count;
            if (line.IndexOf('\0') >= 0 || reply.Reason == "condition_unverified" ||
                reply.Reason == "pending_authorization" || reply.Reason == "not_available" ||
                reply.Reason == "unavailable" || reply.Reason == "missing_selection") return null;
            if (a == 0 && n == 0 && Clause.KeepChoice.IsMatch(line))
                return RevisitPreview(frame,tick,offered,subject);
            if (a == 0 && n <= 1 && Clause.OtherChoice.IsMatch(line))
            {
                // Compare every member *before* checking permission. Never
                // use eligibility to turn a three-way tie into a binary pair.
                var group = n == 1 ? u.Names[0].Ids : null;
                string other = "";
                bool hasPrevious = false;
                foreach (var item in frame.Items)
                {
                    if (group != null && !group.Contains(item.Id)) continue;
                    if (item.Id == subject) hasPrevious = true;
                    else if (other != "") return Hold("which_object");
                    else other = item.Id;
                }
                if (!hasPrevious || other == "") return Hold("which_object");
                return BindEditPair(offered, other, "other_member", text, frame, tick);
            }
            if (u.Collision || a > 2 || n > 1) return null;
            if (a <= 1 && n == 1 && Clause.ReplaceAfterReason.IsMatch(line))
            {
                if (a == 1 && (!u.Actions[0].Ids.Contains(offered) || ToneStop.IsMatch(u.Actions[0].Alias)))
                    return Hold("unclear_assignment");
                return BindEditPair(offered,u.Names[0].Ids.First(),"change_object",text,frame,tick);
            }
            if (n == 0 && a > 0 && Clause.ReassignAfterReason.IsMatch(line))
            {
                if (a > 1 && !u.Actions[0].Ids.Contains(offered) || u.Actions.Any(op => ToneStop.IsMatch(op.Alias)))
                    return Hold("unclear_assignment");
                return BindEditPair(u.Actions[a-1].Ids.First(),subject,"change_operation",text,frame,tick);
            }
            return null;
        }

        Result AfterQuote(Utterance u, string text, TurnContext frame, long tick, Result reply)
        {
            if (Clause.QuoteCancel.IsMatch(u.Line)) return Hold("closing_withdrawal","cancel");
            if (u.Actions.Count == 0 || u.Names.Count == 0 || u.Collision ||
                reply.Reason == "condition_unverified" || reply.Reason == "pending_authorization" ||
                reply.Reason == "not_available" || reply.Reason == "unavailable" ||
                reply.Reason == "missing_selection" || !Clause.PostQuote.IsMatch(u.Line)) return null;
            var action = u.Actions[u.Actions.Count-1];
            var item = u.Names[u.Names.Count-1];
            if (ToneStop.IsMatch(action.Alias)) return Hold("unverified_expression");
            return BindEditPair(action.Ids.First(),item.Ids.First(),"after_quotation",text,frame,tick);
        }
