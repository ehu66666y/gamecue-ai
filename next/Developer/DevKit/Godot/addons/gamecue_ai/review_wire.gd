extends RefCounted
## The broker accepts one fixed request shape. Never stringify a scene or a free-form envelope.

const MAX_REQUEST := 32 * 1024
const MAX_REPLY := 512
const KINDS := ["bring", "visit", "light", "dialogue", "inspect", "follow", "gesture", "custom"]
const LOCAL_REASONS := ["disabled", "timeout", "limit", "replay", "invalid", "unavailable"]


static func _hex(value: Variant, length: int) -> bool:
	if not value is String or value.length() != length:
		return false
	for c in value:
		if c not in "0123456789abcdef":
			return false
	return true


static func valid_token(token: String) -> bool:
	if not _hex(token, 64):
		return false
	var seen := {}
	for c in token:
		seen[c] = true
	return seen.size() >= 8


static func _language(value: Variant) -> bool:
	if not value is String or value.is_empty() or value.length() > 35:
		return false
	for part in value.split("-"):
		if part.is_empty() or part.length() > 8:
			return false
		for i in part.length():
			var c: int = part.unicode_at(i)
			if not (c >= 48 and c <= 57 or c >= 65 and c <= 90 or c >= 97 and c <= 122):
				return false
	return true


static func _single_line(value: Variant, limit: int) -> bool:
	if not value is String or value.length() > limit:
		return false
	var units: int = value.length()
	var nonblank := false
	for i in value.length():
		var c: int = value.unicode_at(i)
		if c < 32 or (c >= 127 and c <= 159) or (c >= 0x2028 and c <= 0x202e) \
				or (c >= 0x2066 and c <= 0x2069) or (c >= 0xd800 and c <= 0xdfff) or c > 0x10ffff:
			return false
		if c >= 0x10000:
			units += 1
		if c not in [32, 160, 0x1680, 0x202f, 0x205f, 0x3000] and (c < 0x2000 or c > 0x200a):
			nonblank = true
	return nonblank and units <= limit


static func _choice_id(value: Variant, count: int) -> bool:
	return value is String and value.length() == 2 and value[0] == "c" \
			and value.unicode_at(1) >= 49 and value.unicode_at(1) <= 48 + count


static func valid_request(data: Dictionary) -> bool:
	if data.size() != 6 or not data.has_all(["id", "revision", "text", "lang", "deadlineMs", "choices"]):
		return false
	if not _hex(data.id, 32) or not data.revision is int or data.revision < 0 or data.revision > 2147483647 \
			or not data.deadlineMs is int or data.deadlineMs < 1 or data.deadlineMs > 10000 \
			or not _language(data.lang) or not _single_line(data.text, 1024) \
			or not data.choices is Array or data.choices.is_empty() or data.choices.size() > 8:
		return false
	var ids := {}
	var ranks := {}
	var count: int = data.choices.size()
	for choice in data.choices:
		if not choice is Dictionary or choice.size() != 4 or not choice.has_all(["id", "label", "kind", "rank"]):
			return false
		if not _choice_id(choice.id, count) or ids.has(choice.id) or not _single_line(choice.label, 120) \
				or not choice.kind is String or choice.kind not in KINDS or not choice.rank is int \
				or choice.rank < 1 or choice.rank > count or ranks.has(choice.rank):
			return false
		ids[choice.id] = true
		ranks[choice.rank] = true
	return true


static func json_headers(headers: PackedStringArray) -> bool:
	var found := false
	for header in headers:
		var pair := header.split(":", true, 1)
		if pair.size() != 2:
			return false
		var name := pair[0].strip_edges().to_lower()
		if name == "content-encoding":
			return false
		if name != "content-type":
			continue
		if found:
			return false
		found = true
		var parts := pair[1].to_lower().split(";")
		if parts[0].strip_edges() != "application/json" or parts.size() > 2:
			return false
		if parts.size() == 2:
			var charset := parts[1].split("=")
			if charset.size() != 2 or charset[0].strip_edges() != "charset" \
					or charset[1].strip_edges() not in ["utf-8", '"utf-8"']:
				return false
	return found


static func _unquote(value: String) -> String:
	if value.length() < 2 or value[0] != '"' or value[-1] != '"':
		return ""
	return value.substr(1, value.length() - 2)


static func decode(body: PackedByteArray, id: String, revision: int, count: int) -> Dictionary:
	# Every reply token has a known ASCII spelling. Reject escapes, nesting, duplicate
	# keys and non-integer revisions before any permissive JSON conversion can erase them.
	if body.size() > MAX_REPLY:
		return {}
	for c in body:
		if c > 126 or (c < 32 and c not in [9, 10, 13]):
			return {}
	var text := body.get_string_from_ascii().strip_edges()
	if not text.begins_with("{") or not text.ends_with("}"):
		return {}
	var fields := {}
	for item in text.substr(1, text.length() - 2).split(","):
		var pair := item.split(":")
		if pair.size() != 2 or fields.size() == 6:
			return {}
		var key := _unquote(pair[0].strip_edges())
		if key.is_empty() or fields.has(key):
			return {}
		var value := pair[1].strip_edges()
		if key == "revision":
			if value != str(revision):
				return {}
			fields[key] = revision
		else:
			value = _unquote(value)
			if value.is_empty():
				return {}
			fields[key] = value
	var has_choice := fields.has("choiceId")
	if fields.size() != (6 if has_choice else 5) or not fields.has_all(["id", "revision", "decision", "source", "reason"]) \
			or fields.id != id:
		return {}
	if fields.source == "local":
		if fields.decision != "abstain" or has_choice or fields.reason not in LOCAL_REASONS:
			return {}
	else:
		if fields.source not in ["gguf", "lan", "remote"] or fields.reason != "ok":
			return {}
		if fields.decision == "preview":
			if not _choice_id(fields.get("choiceId"), count):
				return {}
		elif has_choice or fields.decision not in ["clarify", "abstain"]:
			return {}
	return fields
