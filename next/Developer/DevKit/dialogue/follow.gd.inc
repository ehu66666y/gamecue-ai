	var rows := []
	var tick := 0
	for turn: Array in data.turns:
		if turn.size() != 6:
			push_error("Expected masked dialogue")
			quit(1)
			return
		var slot: Array = slots[turn[0]]
		var session: Commands = slot[0]
		var original: Dictionary = slot[1]
		var text: String = turn[2]
		var offer: String = turn[3]
		var lead: String = turn[4]
		var mode: String = turn[5]
		tick += 1
		var now := tick * 2000
		var probe := Probe.new()
		probe.frame = original
		probe.mode = mode
		probe.port = Port.new(session,original.actor,probe.look,probe.gate,probe.apply,30)
		var port := probe.port
		if not offer.is_empty() and not port.offer(offer,now):
			push_error("Unavailable offer")
			quit(1)
			return
		var seed := port.ask(lead,now+1) if not lead.is_empty() else {}
		var preview: bool = seed.get("route") == "preview"
		var reserved := preview and port.confirm(seed,now+2)
		var old := port.begin(now+3)
		if old == null:
			push_error("No draft")
			quit(2)
			return
		if mode == "retire":
			port.stop()
		if mode == "new_frame":
			probe.replace()
		if mode == "smalltalk":
			port.ask("What time is it?",now+3)
		if mode == "withdraw":
			port.ask("Cancel.",now+3)
		if mode == "quota":
			port.ask(lead,now+3)
			port.ask(lead,now+3)
		var t := now + (41 if mode == "late_topic" else 4)
		var begin := Time.get_ticks_usec()
		var draft := port.begin(t)
		if mode == "edit_frame":
			probe.replace()
		if mode == "too_late":
			t += 30
		var reply := port.submit(draft,text,t+1)
		var elapsed := Time.get_ticks_usec() - begin
		var proposed: bool = reply.route == "preview"
		var held := is_same(reply,port.pending())
		if held != proposed:
			push_error("Preview mismatch")
			quit(3)
			return
		var delayed: String = port.submit(old,lead,t+2).route
		var stale := delayed != "stale" or port.confirm(seed,t+2) or port.settle(seed,t+2)
		var early := port.settle(reply,t+3)
		var go := false
		var done := false
		var count := probe.writes
		if mode != "passive":
			if mode == "before":
				port.stop()
			if mode == "changed":
				probe.replace()
			probe.allowed = mode != "denied"
			probe.interrupt = mode == "interrupt_guard"
			go = port.confirm(reply,t+4)
			if mode == "after":
				port.stop()
			if mode == "replace":
				probe.replace()
			if mode == "late_deny":
				probe.allowed = false
			if mode == "interrupt_write":
				probe.interrupt = true
			if mode == "new_input":
				port.begin(t+5)
			if mode == "roll_back":
				t -= 4
			if mode == "timeout":
				t += 350
			done = port.settle(reply,t+6)
		var repeated := port.settle(reply,t+7)
		port.stop()
		rows.append({"tick":tick, "input":turn, "route":reply.route, "verb":reply.verb, "target":reply.target,
			"reason":reply.reason, "ticks":elapsed, "hasToken":proposed, "canConfirm":held,
			"previous":preview, "reserved":reserved, "stale":stale or early or count != 0,
			"accepted":go, "settled":done, "repeated":repeated, "writes":probe.writes,
			"writtenVerb":probe.written_verb, "writtenTarget":probe.written_target,
			"priorVerb":seed.get("verb",""), "priorTarget":seed.get("target","")})
		probe.port = null
