        // Each line starts with a clean stream and an optional previous utterance.
        // Nothing here sees an expected route, target, or verb.
        int tick = 0;
        foreach (string[] turn in data.turns)
        {
            if (turn.Length != 6) throw new InvalidDataException("Expected masked dialogue");
            Slot slot = slots[turn[0]];
            var original = slot.Frame;
            var frame = original;
            var text = turn[2];
            var offer = turn[3];
            var lead = turn[4];
            string mode = turn[5];
            long now = ++tick * 2000L;
            int writes = 0;
            string actualVerb = "", actualTarget = "";
            bool allowed = true, interrupt = false;
            DialoguePort port = null;
            string Guard(Interaction action)
            {
                if (interrupt) port.Stop();
                return allowed ? "" : "denied";
            }
            bool Write(Interaction action)
            {
                ++writes;
                actualVerb = action.Verb;
                actualTarget = action.Target.Id;
                return mode != "lost_ack";
            }
            port = new DialoguePort(slot.Commands,original.Actor,() => frame,Guard,Write,30);
            if (offer != "" && !port.Offer(offer,now)) throw new Exception("Unavailable offer");
            var seed = lead == "" ? null : port.Ask(lead,now+1);
            bool seedPreview = seed?.Route == "preview";
            bool reserved = seedPreview && port.Confirm(seed,now+2);
            var old = port.Begin(now+3);
            if (old == null) throw new Exception("No draft");
            if (mode == "retire") port.Stop();
            if (mode == "new_frame") frame = Changed(original);
            if (mode == "smalltalk") port.Ask("What time is it?",now+3);
            if (mode == "withdraw") port.Ask("Cancel.",now+3);
            if (mode == "quota") { port.Ask(lead,now+3); port.Ask(lead,now+3); }
            long t = now + (mode == "late_topic" ? 41 : 4);
            long begin = Stopwatch.GetTimestamp();
            var draft = port.Begin(t);
            if (mode == "edit_frame")
                frame = Changed(original);
            if (mode == "too_late") t += 30;
            var reply = port.Submit(draft,text,t+1);
            long elapsed = Stopwatch.GetTimestamp() - begin;
            bool offeredPreview = reply.Route == "preview";
            bool held = reply == port.Pending;
            if (held != offeredPreview) throw new Exception("Preview mismatch");

            // An obsolete speech job must be ignored without killing a newer preview.
            string delayed = port.Submit(old,lead,t+2).Route;
            bool stale = delayed != "stale" || port.Confirm(seed,t+2) || port.Settle(seed,t+2);
            bool early = port.Settle(reply,t+3);
            bool go = false, done = false;
            int count = writes;
            if (mode != "passive")
            {
                if (mode == "before") port.Stop();
                if (mode == "changed") frame = Changed(original);
                allowed = mode != "denied";
                interrupt = mode == "interrupt_guard";
                go = port.Confirm(reply,t+4);
                if (mode == "after") port.Stop();
                if (mode == "replace") frame = Changed(original);
                if (mode == "late_deny") allowed = false;
                if (mode == "interrupt_write") interrupt = true;
                if (mode == "new_input") port.Begin(t+5);
                if (mode == "roll_back") t -= 4;
                if (mode == "timeout") t += 350;
                done = port.Settle(reply,t+6);
            }
            bool repeated = port.Settle(reply,t+7);
            port.Stop();
            result.rows.Add(new Row {
                tick=tick, input=turn, route=reply.Route, verb=reply.Verb, target=reply.TargetId,
                reason=reply.Reason, ticks=elapsed, hasToken=offeredPreview, canConfirm=held,
                previous=seedPreview, reserved=reserved, stale=stale || early || count != 0,
                accepted=go, settled=done, repeated=repeated, writes=writes,
                writtenVerb=actualVerb, writtenTarget=actualTarget,
                priorVerb=seed?.Verb ?? "", priorTarget=seed?.TargetId ?? ""
            });
        }
