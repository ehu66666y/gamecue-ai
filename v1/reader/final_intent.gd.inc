# A last cancellation wins independently of the item vocabulary. A replacement
# must bind its own operation and object on the current authorized frame.
# V1_PATTERNS

func _v1_boundary(folded: String, scan: Dictionary) -> String:
	if _v1_detached.search(folded) != null:
		return "closing_withdrawal" if _cl_disown.search(folded) != null else "reported_turn"
	if folded.length() <= 192 and (folded.length() <= 96 or folded.to_utf16_buffer().size() <= 384):
		if _cl_keep_prior.search(folded) != null:
			return "prior_unconfirmed"
		if _cl_cancel_prior.search(folded) != null:
			return "closing_withdrawal"
		if _cl_earlier_task.search(folded) != null:
			return "prior_disposition"
	var revoke := _v1_veto.search(folded)
	if revoke == null:
		revoke = _v1_interrupt.search(folded)
	if revoke != null and (revoke.get_start() == 0 or _v1_reported.search(folded.left(revoke.get_start())) == null):
		return "closing_withdrawal"
	if _v1_partial.search(folded) != null:
		return "incomplete_revision"
	return "await_signal" if _v1_deferred.search(folded) != null else ""


static func _v1_sealed(boundary: String) -> bool:
	return not boundary.is_empty() and boundary != "await_signal"


func _v1_finish(boundary: String) -> Dictionary:
	_current = _hold(boundary, "cancel" if boundary == "closing_withdrawal" else (
			"none" if boundary == "reported_turn" else "clarify"))
	return current()


func _answer(text: String, frame: Dictionary, tick: int, offered_verb: String, subject: String) -> Dictionary:
	var scan := {}
	var reply := _read_candidate(text, frame, tick, offered_verb, subject, scan)
	if (text.is_empty() or text.length() > 256 or frame.is_empty()
			or reply.reason in ["invalid","timeout","stale"]
			or reply.route not in ["preview","none","clarify","cancel"]
			or (text.length() > 128 and text.to_utf16_buffer().size() > 512)):
		return reply
	var folded: String = scan.text if scan.has("text") else Language._normalize(text)
	var boundary: String = scan.boundary if scan.has("boundary") else _v1_boundary(folded, scan)
	# Recover only a complete replacement. The old ticket is never reused.
	if boundary == "prior_disposition":
		var choice: Dictionary = scan.turn if scan.has("turn") else _mark(folded,frame.items)
		if _cl_reject_both.search(choice.line) != null:
			_current = _hold("closing_withdrawal","cancel")
		elif choice.collision or reply.reason == "alias_collision":
			_current = _hold("unresolved_replacement")
		elif (choice.actions.size() != 1 or choice.names.size() != 1
				or choice.verbs.size() != 1 or choice.targets.size() != 1
				or _cl_new_request.search(choice.line) == null):
			_current = _hold("unclear_prior_scope")
		else:
			var replacement: String = choice.targets.keys()[0]
			var operation: String = choice.verbs.keys()[0]
			if (offered_verb.is_empty() or subject.is_empty() or (replacement == subject
					and operation == offered_verb)):
				_current = _hold("unclear_prior_scope")
			else:
				_current = _bind_edit_pair(operation,replacement,"replaces_deferred",
						folded,frame,tick,scan.get("scene",{}))
		return current()
	if (boundary in ["","reported_turn","resolved"] and scan.has("text") and folded.length() <= 192
			and _cl_quote_hint.search(folded) != null):
		if not scan.has("turn"):
			scan.turn = _mark(folded,frame.items)
		var fresh := _after_quote(scan.turn,folded,frame,tick,reply,scan.get("scene",{}))
		if not fresh.is_empty():
			_current = fresh
			return current()
	if (boundary == "incomplete_revision" and _glossary != null and folded.length() <= 192
			and not subject.is_empty() and not offered_verb.is_empty() and reply.reason != "alias_collision"):
		var clarified: Dictionary = scan.turn if scan.has("turn") else _mark(folded,frame.items)
		if (not clarified.collision and clarified.names.size() == 1 and clarified.actions.is_empty()
				and not clarified.targets.has(subject) and _cl_cleft_edit.search(clarified.line) != null):
			_current = _bind_edit_pair(offered_verb,clarified.targets.keys()[0],"clarified_subject",
					folded,frame,tick,scan.get("scene",{}))
			return current()
	if _v1_sealed(boundary) and boundary != "resolved":
		return _v1_finish(boundary)
	if (boundary in ["","await_signal"] and _glossary != null and subject == "" and offered_verb == ""
			and folded.length() <= 192 and (folded.length() <= 96 or folded.to_utf16_buffer().size() <= 384)
			and _cl_outcome_hint.search(folded) != null):
		if not scan.has("turn"):
			scan.turn = _mark(folded,frame.items)
		var effect := _outcome_request(scan.turn,folded,frame,tick,reply,scan.get("scene",{}),boundary == "await_signal")
		if not effect.is_empty():
			_current = effect
			return current()
	if boundary == "await_signal":
		# Postpone only an explicitly identified prior operation.
		if (_glossary != null and subject != "" and offered_verb != "" and folded.contains("再")
				and folded.length() <= 192 and (folded.length() <= 96 or folded.to_utf16_buffer().size() <= 384)
				and _cl_resume_hint.search(folded) != null):
			var shift: Dictionary = scan.turn if scan.has("turn") else _mark(folded,frame.items)
			if (shift.names.is_empty() and shift.actions.size() == 2
					and _cl_defer_prior_operator.search(shift.line) != null):
				var result := _resume_request(shift,folded,frame,tick,offered_verb,subject,reply,scan.get("scene",{}))
				if not result.is_empty():
					_current = result
					return current()
		if (reply.route == "preview" or (reply.reason == "deferred" and subject == ""
				and offered_verb == "" and _cl_later_task.search(folded) != null)):
			_current = _hold(boundary)
			return current()
		return reply
	var marked: Dictionary = scan.get("turn", {})
	if reply.route == "cancel" and _cl_aside_hint.search(folded) != null and _cl_aside.search(folded) != null:
		_current = _hold("background_statement","none")
		return current()
	if _cl_stance_hint.search(folded) != null:
		if _cl_no_authority.search(folded) != null:
			_current = _hold("withheld_permission","cancel")
			return current()
		if _cl_framing.search(folded) != null:
			_current = reply if reply.route == "cancel" else _hold("staged_speech","none")
			return current()
		if _cl_undecided.search(folded) != null:
			_current = reply if reply.route == "cancel" else _hold("speaker_undecided")
			return current()
	if _cl_mode_hint.search(folded) != null:
		if marked.is_empty():
			marked = _mark(folded,frame.items)
		if not marked.actions.is_empty():
			var polarity := _guard_predicate(marked,folded,frame,tick,reply,scan.get("scene",{}))
			if not polarity.is_empty():
				_current = polarity
				return current()
	if (folded.length() <= 192 and _glossary != null
			and _cl_resume_hint.search(folded) != null
			and (folded.length() <= 96 or folded.to_utf16_buffer().size() <= 384)):
		if marked.is_empty():
			marked = _mark(folded,frame.items)
		var resumed := _resume_request(marked,folded,frame,tick,offered_verb,subject,reply,scan.get("scene",{}))
		if not resumed.is_empty():
			_current = resumed
			return current()
	if (_cl_roles_hint.search(folded) != null or _cl_allocation_hint.search(folded) != null
			or _cl_background_hint.search(folded) != null):
		if marked.is_empty():
			marked = _mark(folded,frame.items)
		var role := _read_roles(marked,folded,frame,tick,offered_verb,subject,reply,scan.get("scene",{}))
		if not role.is_empty():
			_current = role
			return current()
	if subject != "" and offered_verb != "" and _cl_carry_hint.search(folded) != null:
		if marked.is_empty():
			marked = _mark(folded,frame.items)
		var change := _change_choice(marked,folded,frame,tick,offered_verb,subject,reply,scan.get("scene",{}))
		if not change.is_empty():
			_current = change
			return current()
	if _cl_reject_cue.search(folded) != null:
		if marked.is_empty():
			marked = _mark(folded, frame.items)
		var guarded := _operand_guard(folded,frame,tick,offered_verb,reply,marked,scan.get("scene",{}))
		if not guarded.is_empty():
			_current = guarded
			return current()
	if _cl_reconsider.search(folded) != null:
		if marked.is_empty():
			marked = _mark(folded,frame.items)
		var corrected := _reconsider(folded,frame,tick,offered_verb,subject,reply,marked,scan.get("scene",{}))
		if not corrected.is_empty():
			_current = corrected
			return current()
	if (boundary == "resolved" or _glossary == null or folded.length() > 192
			or (folded.length() > 96 and folded.to_utf16_buffer().size() > 384)):
		return reply
	if _v1_pivot.search(folded) != null and _v1_indirect.search(folded) == null:
		var part := folded
		if reply.reason == "alias_collision" or _v1_barrier.search(folded) != null:
			var start := _v1_fresh.search(folded)
			if start == null:
				return reply
			part = folded.substr(start.get_end())
			if _v1_barrier.search(part) != null:
				return reply
		var scoped := _mark(part, frame.items) if marked.is_empty() or part != folded else marked
		var edit := _final_replacement(scoped, part, frame, tick, reply, scan.get("scene",{}))
		if not edit.is_empty():
			_current = edit
			return current()
	if reply.reason == "alias_collision":
		return reply
	if reply.route == "cancel" and reply.reason == "withdrawn" and subject.is_empty():
		var unresolved := _mark(folded, frame.items) if marked.is_empty() else marked
		if (unresolved.actions.size() == 1
				and ((unresolved.names.is_empty() and _v1_unbound.search(unresolved.line) != null) or
					(_v1_precaution.search(unresolved.line) != null and _missing_scene(folded, frame, scan.get("scene", {}))))):
			_current = _hold("request_without_topic")
			return current()
	if reply.route != "preview" and reply.reason not in ["final_withdrawal","withdrawn_tail","last_sentence",
			"group_withdrawal","closing_withdrawal","unavailable","not_available","unseen_landmark",
			"missing_selection","condition_unverified","pending_authorization"]:
		if marked.is_empty() and (folded.contains(",") or folded.contains(".")):
			marked = _mark(folded, frame.items)
		if not marked.is_empty():
			var recovered := _v1_second_reading(marked, folded, frame, tick, offered_verb, subject, scan.get("scene",{}))
			if not recovered.is_empty():
				_current = recovered
				return current()
	return reply


func _final_replacement(u: Dictionary, text: String, frame: Dictionary, tick: int,
		candidate: Dictionary, scene: Dictionary) -> Dictionary:
	if u.actions.is_empty() or u.names.is_empty():
		return {}
	var change := _v1_replace.search(u.line)
	if change == null:
		return {}
	var op: Dictionary = u.actions.back()
	var noun: Dictionary = u.names.back()
	if (op.position < change.get_start() or noun.position < change.get_start() or op.ids.size() != 1
			or noun.ids.size() != 1 or u.get("invalid_role",false) or _missing_scene(text,frame,scene)):
		return _hold("unresolved_replacement")
	var action: String = op.ids.keys()[0]
	var target: String = noun.ids.keys()[0]
	if candidate.route == "preview" and candidate.verb == action and candidate.target == target:
		return candidate
	return _bind_edit_pair(action, target, "last_complete_request", text, frame, tick, scene)
