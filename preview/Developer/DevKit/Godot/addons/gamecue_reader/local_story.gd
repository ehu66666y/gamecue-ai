extends RefCounted
## Opt-in provider for StoryWorker. No connections until a valid submission.
const Worker := preload("story_worker.gd")
const Wire := preload("local_story_wire.gd")
const ALNUM := "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
const HEADER_LIMIT := 4096
const BODY_LIMIT := 16384
const MAX_MS := 15000


static func start(worker: Worker, port: Variant, model: Variant) -> bool:
	if worker == null or not port is int or port < 1 or port > 65535 or not model is String or \
			model.is_empty() or model.length() > 96 or model[0] not in ALNUM or \
			":/" in model or "//" in model or ".." in model:
		return false
	for c in model:
		if c not in ALNUM + "_./:+-":
			return false
	return worker.start_provider(_provide.bind(port, model))


static func _request(instructions: String, prompt: String, port: int, model: String) -> PackedByteArray:
	var body := JSON.stringify({"model":model, "stream":false, "n":1, "temperature":0, "max_tokens":24,
		"messages":[{"role":"system", "content":instructions},
			{"role":"user", "content":prompt}]}, "", false)
	var request := "POST /v1/chat/completions HTTP/1.1\r\nHost: 127.0.0.1:%d\r\n" + \
			"Content-Type: application/json\r\nAccept: application/json\r\nConnection: close\r\n" + \
			"Content-Length: %d\r\n\r\n%s"
	return (request % [port, body.length(), body]).to_ascii_buffer()


static func _body(data: PackedByteArray) -> String:
	for b in data:
		if b > 126 or (b < 32 and b not in [9,10,13]):
			return ""
	var text := data.get_string_from_ascii()
	var split := text.find("\r\n\r\n")
	var length := data.size() - split - 4
	if split < 0 or split + 4 > HEADER_LIMIT or length > BODY_LIMIT:
		return ""
	var lines := text.left(split).split("\r\n")
	if RegEx.create_from_string(r"\AHTTP/1\.[01] 200(?: [ -~]*)?\z").search(lines[0]) == null:
		return ""
	var headers := {}
	var field := RegEx.create_from_string(r"\A[A-Za-z0-9-]+:[ \t\x21-\x7e]*\z")
	for i in range(1, lines.size()):
		var line := lines[i]
		if field.search(line) == null:
			return ""
		var colon := line.find(":")
		var key := line.left(colon).to_lower()
		if headers.has(key) or key in ["transfer-encoding","content-encoding","location","upgrade",
				"trailer","content-range","refresh","proxy-authenticate","www-authenticate"]:
			return ""
		headers[key] = line.substr(colon + 1).strip_edges().to_lower()
	var mime := RegEx.create_from_string(r"\Aapplication/json(?:[ \t]*;[ \t]*charset=utf-8)?\z")
	if mime.search(headers.get("content-type", "")) == null or headers.get("content-length") != str(length):
		return ""
	return text.substr(split + 4)


# One short-lived TCP connection. No URL, DNS, proxy, redirects, auth or retries.
static func _exchange(tcp: StreamPeerTCP, packet: PackedByteArray, deadline: int, stop: Callable) -> String:
	var sent := 0
	var data := PackedByteArray()
	while Time.get_ticks_msec() < deadline and not stop.call():
		tcp.poll()
		match tcp.get_status():
			StreamPeerTCP.STATUS_CONNECTING:
				pass
			StreamPeerTCP.STATUS_CONNECTED:
				if sent < packet.size():
					var wrote := tcp.put_partial_data(packet.slice(sent))
					if wrote[0] != OK:
						return ""
					sent += int(wrote[1])
				elif tcp.get_available_bytes() > 0:
					var room := HEADER_LIMIT + BODY_LIMIT + 1 - data.size()
					var read := tcp.get_partial_data(mini(room, tcp.get_available_bytes()))
					if read[0] != OK:
						return ""
					data.append_array(read[1])
					if data.size() > HEADER_LIMIT + BODY_LIMIT:
						return ""
			StreamPeerTCP.STATUS_NONE:
				return _body(data) if sent == packet.size() else ""
			_:
				return ""
		OS.delay_msec(2)
	return ""


static func _provide(instructions: String, prompt: String, count: int, budget: int,
		stop: Callable, port: int, model: String) -> String:
	var deadline := Time.get_ticks_msec() + mini(budget, MAX_MS)
	var wire := Wire.new()
	if stop.call() or not wire.permitted(instructions, prompt, count):
		return ""
	var packet := _request(instructions, prompt, port, model)
	var tcp := StreamPeerTCP.new()
	if Time.get_ticks_msec() >= deadline or stop.call():
		return ""
	var body := ""
	if tcp.connect_to_host("127.0.0.1", port) == OK:
		body = _exchange(tcp, packet, deadline, stop)
	tcp.disconnect_from_host()
	# An error must never be mistaken for a witnessed, intentional choice zero.
	if body.is_empty() or Time.get_ticks_msec() >= deadline or stop.call():
		return ""
	var result := wire.reply(body, model, count)
	return "" if Time.get_ticks_msec() >= deadline or stop.call() else result
