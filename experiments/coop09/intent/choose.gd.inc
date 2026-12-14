# A question or an unresolved choice cannot use the preview.
if _head.has("Stop",line) or (_head.has("Retract",line) and not several and \
		score[2] > score[0] and score[7] > score[5] and \
		score[2] > score[3] and score[7] > score[8]):
	return _hold("withdrawn","cancel")
if _head.has("DoubleNo",line):
	return _hold("both_rejected","none")
if (a > 0 or n > 0) and _head.has("NotChosen",line) and not _head.has("NonDirective",line) and \
		not (several and _head.has("Resume",line)):
	return _hold("alternatives")
if n == 0 and (a > 0 or first.route == "preview" or (prior != "" and _head.has("Spatial",line))) and \
		_head.has("UnknownLandmark",line):
	return _hold("unseen_landmark")
if ((prior != "" and n == 0 and a == 0) or several) and _head.has("Indecision",line):
	return _hold("not_sure")
if _head.has("Query",line) and not _head.has("Courtesy",line) and not (several and _head.has("Resume",line)) and \
		not (a == 1 and p > 2 and c > 1 and _head.has("RequestFocus",line) and not _head.has("Hypothetical",line)):
	return _hold("information","none")
if _head.has("Refusal",line) or _head.has("NonDirective",line):
	return _hold("mention","none") if first.route == "preview" else first
if n > 0 and _head.has("LookElsewhere",line):
	return _hold("outside")
# All rereads still go through the host and yield a fresh receipt or nothing.
if not u.collision and u.verbs.size() <= 1 and not dangling and \
		first.reason not in ["unavailable","verb_collision","ambiguous","unresolved_order","missing_axis","undecided"]:
	var active: String = prior if a == 0 else u.verbs.keys()[0]
	if active != "" and (prior == "" or active == prior):
		if prior != "" and a == 0 and n == 2 and several and p > 1 and c > 1:
			if _head.has("Retrospect",line) or _head.has("Reserved",line):
				return _recheck(u.names[0].term,"assignment",u.names[0].ids.keys()[0],"",frame,tick,active)
			if _head.has("ReplaceOffer",line):
				return _recheck(u.names[1].term,"replacement",u.names[1].ids.keys()[0],"",frame,tick,active)
		if n == 1 and a == 0 and prior != "" and _head.has("Choice",line) and _head.has("StrongChoice",line) and \
				not _head.has("OfferVeto",line) and not _head.has("Tripwire",line) and \
				not _head.has("MissingTail",line.substr(item_at+1)) and p > -0.7 and c > -1.4 and \
				score[2] < score[0]-1 and score[7] < score[5]-1:
			return _recheck(u.names[0].term,"selection",u.names[0].ids.keys()[0],"",frame,tick,active)
		if n == 1 and a == 1 and first.route != "preview" and _head.has("Courtesy",line) and \
				not _head.has("Reject",line) and not _head.has("Tripwire",line) and not _head.has("Correction",line) and not report and \
				not _qualified(line,u.names[0]) and p > 0.3 and c > 0.3:
			return _recheck(u.names[0].term,"request",u.names[0].ids.keys()[0],"",frame,tick,active)
