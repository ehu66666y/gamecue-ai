extends RefCounted
## Optional background story adviser. The host owns tickets and permission.
## Poll from the game thread. Always close on scene exit, including during warmup.

class Reply:
	extends RefCounted
	var job: int
	var wire: String
	var error: String
	var elapsed_ms: int


class Request:
	extends RefCounted
	var job: int
	var instructions: String
	var prompt: String
	var count: int
	var started: int
	var deadline: int


var _mutex := Mutex.new()
var _wake := Semaphore.new()
var _thread := Thread.new()
var _loaded := false
var _closing := false
var _running := false
var _next := 0
var _error := ""
var _pending: Request
var _reply: Reply
# Background thread only.
var _process := {}
var _buffer := ""

var ready: bool:
	get:
		_mutex.lock()
		var value := _loaded and not _closing and not _running and _pending == null
		_mutex.unlock()
		return value

var busy: bool:
	get:
		_mutex.lock()
		var value := _pending != null
		_mutex.unlock()
		return value

var error: String:
	get:
		_mutex.lock()
		var value := _error
		_mutex.unlock()
		return value


## Start once. In a release, optionally supply a trusted SHA-256 compiled into the game.
func start(directory := "", expected_sha256 := "") -> bool:
	if OS.get_name() != "Windows" or _thread.is_started() or _closing:
		return false
	if directory.is_empty():
		var base := OS.get_executable_path().get_base_dir()
		if OS.has_feature("editor"):
			base = ProjectSettings.globalize_path("res://")
		directory = base.path_join("GameCueStory")
	if not directory.is_absolute_path() or directory.replace("\\", "/").begins_with("//"):
		return false
	return _thread.start(_run.bind(directory, expected_sha256, Callable())) == OK


## Optional host callback (instructions, prompt, count, timeout_ms, should_stop) -> String.
## It runs off-thread. Respect should_stop and bound your own I/O, including shutdown.
func start_provider(provider: Callable) -> bool:
	if not provider.is_valid() or _thread.is_started() or _closing:
		return false
	return _thread.start(_run.bind("", "", provider)) == OK


static func _printable(s: String, limit: int) -> bool:
	if s.is_empty() or s.length() > limit or "<" in s or ">" in s:
		return false
	for i in s.length():
		if s.unicode_at(i) < 32 or s.unicode_at(i) > 126:
			return false
	return true


func submit(instructions: String, prompt: String, count: int, timeout_ms := 5000) -> int:
	if count < 1 or count > 8 or timeout_ms < 1 or timeout_ms > 30000 or not ready:
		return 0
	if not _printable(instructions, 2048) or not _printable(prompt, 4096):
		return 0
	var request := Request.new()
	request.instructions = instructions
	request.prompt = prompt
	request.count = count
	request.started = Time.get_ticks_msec()
	request.deadline = request.started + timeout_ms
	_mutex.lock()
	if not _loaded or _pending != null or _running or _closing or _next == 0x7fffffff:
		_mutex.unlock()
		return 0
	_next += 1
	request.job = _next
	_pending = request
	_mutex.unlock()
	_wake.post()
	return request.job


static func _result(request: Request, wire: String, reason: String) -> Reply:
	var result := Reply.new()
	result.job = request.job
	result.wire = wire
	result.error = reason
	result.elapsed_ms = Time.get_ticks_msec() - request.started
	return result


func poll() -> Reply:
	_mutex.lock()
	var result := _reply
	if _pending != null and Time.get_ticks_msec() >= _pending.deadline:
		result = _result(_pending, "", "timeout")
	if result != null:
		_pending = null
		_reply = null
	_mutex.unlock()
	return result


func cancel() -> void:
	_mutex.lock()
	_pending = null
	_reply = null
	_mutex.unlock()


func close() -> void:
	_mutex.lock()
	_closing = true
	_pending = null
	_reply = null
	_mutex.unlock()
	if _thread.is_started():
		_wake.post()
		_thread.wait_to_finish()


func _stopped(request: Request) -> bool:
	_mutex.lock()
	var stop := _closing or _pending != request or Time.get_ticks_msec() >= request.deadline
	_mutex.unlock()
	return stop


func _closed() -> bool:
	_mutex.lock()
	var stop := _closing
	_mutex.unlock()
	return stop


func _run(directory: String, seal: String, provider: Callable) -> void:
	var failure := "" if directory.is_empty() else _open(directory, seal)
	_mutex.lock()
	_loaded = failure.is_empty()
	_error = failure
	_mutex.unlock()
	while failure.is_empty() and not _closed():
		_wake.wait()
		_mutex.lock()
		var request := _pending
		_running = request != null and _reply == null
		_mutex.unlock()
		if not _running:
			continue
		var wire: Variant = ""
		if not _stopped(request):
			var budget := maxi(1, request.deadline - Time.get_ticks_msec())
			if directory.is_empty():
				if provider.is_valid():
					wire = provider.call(request.instructions, request.prompt, request.count,
						budget, _stopped.bind(request))
			else:
				var line := "%d\t%d\t%d\t%s\t%s\n" % [request.job, request.count, budget,
					request.instructions, request.prompt]
				if _send(line):
					wire = _receive(request, request.deadline)
				else:
					wire = null
				if wire == null:
					failure = "transport"
		var result := _result(request, "", "invalid")
		if not failure.is_empty():
			result.error = failure
		elif wire is String and wire.length() <= 64:
			if wire == "inference" or wire == "timeout":
				result.error = wire
			else:
				for i in request.count + 1:
					if wire == '{"choice":%d}' % i:
						result = _result(request, wire, "")
						break
		_mutex.lock()
		_running = false
		if _pending == request:
			_reply = result
		if not failure.is_empty():
			_loaded = false
			_error = failure
		_mutex.unlock()
	_shutdown()


func _open(directory: String, seal: String) -> String:
	var exe := directory.path_join("StoryWorker.exe")
	if not FileAccess.file_exists(exe):
		return "missing"
	var binary := FileAccess.open(exe, FileAccess.READ)
	if binary == null or binary.get_length() > 16777216:
		return "checksum"
	if seal.is_empty():
		var record := FileAccess.open(directory.path_join("StoryWorker.sha256"), FileAccess.READ)
		if record == null or record.get_length() > 66:
			return "checksum"
		seal = record.get_as_text().strip_edges()
	if seal.length() != 64 or FileAccess.get_sha256(exe) != seal.to_lower():
		return "checksum"
	if _closed():
		return "closed"
	_process = OS.execute_with_pipe(exe, [str(OS.get_process_id())], false)
	if _process.is_empty():
		return "launch"
	var response: Variant = _receive(null, Time.get_ticks_msec() + 15000)
	if response == "ready":
		return ""
	return "assets" if response == "fail\tassets" else "load"


func _send(line: String) -> bool:
	return _process.stdio.store_buffer(line.to_ascii_buffer())


# One bounded reply and at most one cancellation acknowledgement. Cancel always
# drains through the acknowledgement even if the original reply crossed it.
func _receive(request: Request, deadline: int) -> Variant:
	var draining := false
	while not _closed():
		var now := Time.get_ticks_msec()
		if request != null and not draining and _stopped(request):
			if not _send("cancel\n"):
				return null
			draining = true
			deadline = Time.get_ticks_msec() + 750
		if now >= deadline:
			return null
		if not "\n" in _buffer:
			var data: PackedByteArray = _process.stdio.get_buffer(64)
			if data.is_empty():
				if not OS.is_process_running(_process.pid):
					return null
				OS.delay_msec(2)
				continue
			_buffer += data.get_string_from_ascii()
			if _buffer.length() > 128:
				return null
			if not "\n" in _buffer:
				continue
		var end := _buffer.find("\n")
		var line := _buffer.left(end)
		_buffer = _buffer.substr(end + 1)
		if request == null:
			return line
		if draining and line == "cancelled":
			return "timeout"
		var prefix := str(request.job) + "\t"
		if not line.begins_with(prefix):
			return null
		if not draining:
			return line.substr(prefix.length())
	return null


func _shutdown() -> void:
	if _process.is_empty():
		return
	var pid: int = _process.pid
	if OS.is_process_running(pid):
		_send("stop\n")
		var end := Time.get_ticks_msec() + 8
		while Time.get_ticks_msec() < end and OS.is_process_running(pid):
			OS.delay_msec(2)
		if OS.is_process_running(pid):
			OS.kill(pid)
	_process.clear()
