	var rows := []
	var tick := 0
	var clock := 1
	var old := {}
	var probe: Probe
	for turn: Array in data.turns:
		var mode: String = turn[5]
		if turn[4] != "":
			if probe != null:
				probe.port.stop()
				probe.port = null
			old = {}
			var slot: Array = slots[turn[0]]
			probe = Probe.new()
			probe.frame = slot[1]
			probe.port = Port.new(slot[0],probe.frame.actor,probe.look,probe.gate,probe.apply,40)
			if not probe.port.configure_edits(int(turn[4])) or (turn[3] != "" and not probe.port.offer(turn[3],clock)):
				push_error("Invalid stream")
				quit(2)
				return
		var port := probe.port
		if mode == "new_object":
			probe.replace()
		if mode == "stop":
			port.stop()
		if mode == "timeout":
			clock += 40
		if mode == "reconfigure" and port.configure_edits(17):
			push_error("Invalid depth")
			quit(2)
			return
		var obsolete := port.begin(clock) if mode == "late_draft" else null
		var before := probe.writes
		var start := Time.get_ticks_usec()
		var draft := port.begin(clock)
		if mode == "replace_mid_input":
			probe.replace()
		var reply := port.revisit_first(clock+1) if mode == "first_button" else (
			port.revisit_previous(clock+1) if mode == "back_button" else port.submit(draft,turn[2],clock+1))
		var elapsed := Time.get_ticks_usec() - start
		var stale: bool = (obsolete != null and port.submit(obsolete,turn[2],clock+2).route != "stale") or \
				port.confirm(old,clock+2) or port.settle(old,clock+2) or port.settle(reply,clock+2)
		var held := is_same(port.pending(),reply)
		probe.written_verb = ""
		probe.written_target = ""
		var attempt := mode in ["reserve","commit","deny","late_deny","replace_after","interrupt"]
		probe.allowed = mode != "deny"
		var go := attempt and port.confirm(reply,clock+3)
		probe.allowed = mode != "late_deny"
		if mode == "replace_after":
			probe.replace()
		if mode == "interrupt":
			port.begin(clock+3)
		var done := attempt and mode != "reserve" and port.settle(reply,clock+4)
		var twice := mode != "reserve" and port.settle(reply,clock+4)
		tick += 1
		rows.append({"tick":tick,"input":turn,"route":reply.route,"verb":reply.verb,"target":reply.target,
			"reason":reply.reason,"ticks":elapsed,"hasToken":held,"canConfirm":held,"stale":stale,
			"accepted":go,"settled":done,"repeated":twice,"writes":probe.writes-before,
			"writtenVerb":probe.written_verb,"writtenTarget":probe.written_target})
		old = reply
		clock += 5
	probe.port.stop()
	probe.port = null
