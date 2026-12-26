        // Separate the player's own work from the controlled actor's work.
        // This step can veto a partial parse but cannot grant a new verb.
        Result ReadRoles(Utterance u, string text, TurnContext frame, long tick, string offered, string subject, Result reply)
        {
            string line = u.Line;
            int a = u.Actions.Count, n = u.Names.Count;
            if (Clause.KeepState.IsMatch(line)) return Hold("preserve_state","cancel");
            if (n == 1 && a <= 1 && !u.Collision && Clause.TimeReference.IsMatch(line))
            {
                var now = PrepareNow(u,text,frame,tick,reply);
                if (now != null) return now;
            }
            if (a == 0)
            {
                if (n == 1 && offered != "" && reply.Route != "cancel" && Clause.TopicObservation.IsMatch(line))
                    return Hold("topic_observation","none");
                return null;
            }
            bool purpose = a == 2 && n == 1 && Clause.PurposeNoun.IsMatch(line);
            if (a == 1 && (Clause.WrongVoice.IsMatch(line) || Clause.OtherShift.IsMatch(line)) ||
                a == 2 && Clause.OutsideTeam.IsMatch(line))
                return Hold("another_actor","none");
            if (a == 1 && offered == "" && subject == "" && (Clause.SpeakerPlan.IsMatch(line) || Clause.OwnWork.IsMatch(line)))
                return Hold("speaker_plan","none");
            if (!purpose && Clause.LaterTask.IsMatch(line) && !Clause.LaterUse.IsMatch(line))
                return reply.Route == "cancel" && (subject != "" || reply.Reason != "deferred") ?
                    reply : Hold("future_task","none");
            if (n > 0 && Clause.BackgroundHint.IsMatch(line) &&
                (a == 1 && Clause.NewStatement.IsMatch(line) || a == 2 && n == 2 && Clause.RevisionContext.IsMatch(line)))
            {
                // The factual preface may mention a different or ambiguous
                // noun. Both operands of the independent final clause must be
                // unique by themselves. The old task grants no authority.
                var action = u.Actions[a-1];
                var item = u.Names[n-1];
                if (action.Ids.Count != 1 || item.Ids.Count != 1 || ToneStop.IsMatch(action.Alias) ||
                    line.IndexOf('\0') >= 0 || reply.Reason == "pending_authorization" ||
                    reply.Reason == "condition_unverified" || reply.Reason == "unavailable" ||
                    reply.Reason == "not_available" || reply.Reason == "missing_selection")
                    return Hold("unclear_assignment");
                return BindEditPair(action.Ids.First(),item.Ids.First(),"new_instruction",text,frame,tick);
            }
            if (a == 1 && n == 2 && Clause.JointObjects.IsMatch(line))
                return reply.Route == "cancel" ? reply : Hold("multiple_targets");
            if (a == 1 && (Clause.OtherTask.IsMatch(line) ||
                           Clause.SpeakerTask.IsMatch(line) && !Request.Service.IsMatch(text)))
                return reply.Route == "cancel" ? reply : Hold("another_actor","none");

            // A full, explicit assignment is required for recovery. A second
            // subject alone must never let us substitute the last noun.
            int index = purpose ? 0 : -1;
            if (a == 2 && n == 2)
            {
                if (Clause.YourPartFirst.IsMatch(line)) index = 0;
                else if (Clause.YourPartLast.IsMatch(line) || Clause.NewJob.IsMatch(line)) index = 1;
            }
            else if (a == 1 && (n == 1 && Clause.YourPartOnly.IsMatch(line) ||
                                n == 2 && (Clause.OtherUntouched.IsMatch(line) || Clause.YourPartFirst.IsMatch(line)))) index = 0;
            if (index < 0) return null;
            if (u.Collision || u.Actions.Any(op => op.Ids.Count != 1 || ToneStop.IsMatch(op.Alias)) ||
                u.Names.Any(name => name.Ids.Count != 1) || line.IndexOf('\0') >= 0 ||
                n == 2 && u.Targets.Count != 2 || reply.Reason == "condition_unverified" ||
                reply.Reason == "pending_authorization" || reply.Reason == "unavailable" ||
                reply.Reason == "not_available" || reply.Reason == "missing_selection")
                return Hold("unclear_assignment");
            var verb = u.Actions[index].Ids.First();
            var target = u.Names[index].Ids.First();
            if (reply.Route == "preview" && reply.Verb == verb && reply.TargetId == target) return reply;
            return BindEditPair(verb,target,"assigned_action",text,frame,tick);
        }

        Result PrepareNow(Utterance u, string text, TurnContext frame, long tick, Result reply)
        {
            if (reply.Reason == "pending_authorization" || reply.Reason == "condition_unverified" ||
                reply.Reason == "not_available" || reply.Reason == "unavailable" ||
                reply.Reason == "missing_selection") return null;
            string op = "";
            if (u.Actions.Count == 1 && Clause.PrepareNow.IsMatch(u.Line))
            {
                if (ToneStop.IsMatch(u.Actions[0].Alias)) return Hold("unverified_expression");
                op = u.Actions[0].Ids.First();
            }
            else
            {
                var match = Clause.PrepareParticle.Match(u.Line);
                if (!match.Success) return null;
                string key = (u.Actions.Count == 0 ? match.Groups[1].Value : u.Actions[0].Alias)
                    + " " + match.Groups[2].Value;
                foreach (var entry in vocabulary)
                {
                    if (entry.alias != key) continue;
                    if (entry.role != Verb || ToneStop.IsMatch(key) || op != "" && entry.key != op)
                        return Hold("unresolved_particle");
                    op = entry.key;
                }
                if (op == "") return Hold("unresolved_particle");
            }
            return BindEditPair(op,u.Names[0].Ids.First(),"prepare_now",text,frame,tick);
        }
