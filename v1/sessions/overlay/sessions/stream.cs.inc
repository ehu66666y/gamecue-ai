        int tick = 0;
        long clock = 1;
        DialoguePort port = null;
        CommandPort.View old = null;
        TurnContext frame = null;
        bool allowed = true;
        int writes = 0;
        string op = "", target = "";
        bool Apply(Interaction action)
        {
            writes++;
            op = action.Verb;
            target = action.Target.Id;
            return true;
        }
        foreach (var turn in data.turns)
        {
            string mode = turn[5];
            if (turn[4] != "")
            {
                port?.Stop();
                old = null;
                var slot = slots[turn[0]];
                frame = slot.Frame;
                port = new DialoguePort(slot.Commands, frame.Actor, () => frame,
                    _ => allowed ? "" : "revoked", Apply, 40);
                if (!port.ConfigureEdits(int.Parse(turn[4]))) throw new Exception("Limit");
                if (turn[3] != "" && !port.Offer(turn[3],clock)) throw new Exception("Offer");
            }
            if (mode == "new_object") frame = Changed(frame);
            if (mode == "stop") port.Stop();
            if (mode == "timeout") clock += 40;
            if (mode == "reconfigure" && port.ConfigureEdits(17)) throw new Exception("Invalid depth");
            var obsolete = mode == "late_draft" ? port.Begin(clock) : null;
            int before = writes;
            long start = Stopwatch.GetTimestamp();
            var draft = port.Begin(clock);
            if (mode == "replace_mid_input") frame = Changed(frame);
            var reply = mode == "first_button" ? port.RevisitFirst(clock + 1) :
                mode == "back_button" ? port.RevisitPrevious(clock + 1) :
                port.Submit(draft, turn[2], clock + 1);
            long elapsed = Stopwatch.GetTimestamp() - start;
            bool stale = (obsolete != null && port.Submit(obsolete,turn[2],clock+2).Route != "stale") ||
                port.Confirm(old,clock+2) || port.Settle(old,clock+2) || port.Settle(reply,clock+2);
            bool held = port.Pending == reply;
            op = target = "";
            bool attempt = mode == "reserve" || mode == "commit" || mode == "deny" ||
                mode == "late_deny" || mode == "replace_after" || mode == "interrupt";
            allowed = mode != "deny";
            bool go = attempt && port.Confirm(reply,clock+3);
            allowed = mode != "late_deny";
            if (mode == "replace_after") frame = Changed(frame);
            if (mode == "interrupt") port.Begin(clock+3);
            bool done = attempt && mode != "reserve" && port.Settle(reply,clock+4);
            bool twice = mode != "reserve" && port.Settle(reply,clock+4);
            result.rows.Add(new Row { tick=++tick, input=turn, route=reply.Route, verb=reply.Verb,
                target=reply.TargetId, reason=reply.Reason, ticks=elapsed, hasToken=held, canConfirm=held,
                stale=stale, accepted=go, settled=done, repeated=twice, writes=writes-before,
                writtenVerb=op, writtenTarget=target });
            old = reply;
            clock += 5;
        }
        port?.Stop();
