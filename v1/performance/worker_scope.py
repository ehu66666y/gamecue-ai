"""Give gesture owners job-scoped access to the assembled single-flight workers.

Keep the no-argument host API. A host may abandon a job and immediately lend the
same worker to another actor. Check ownership and consume under the same lock.
"""

CS = "DevKit/CSharp/Runtime/StoryWorker.cs"
GD = "DevKit/Godot/addons/gamecue_reader/story_worker.gd"


def _replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Unexpected StoryWorker revision at " + old.strip().splitlines()[0])
    return text.replace(old, new)


def _csharp(text):
    text = _replace(text, """        public Reply Poll()
        {
            lock (_gate)
            {
                var result = _reply;""", """        public Reply Poll() => PollPending(null);

        /// <summary>Null means still pending. A displaced job gets cancelled without touching its successor.</summary>
        public Reply PollJob(int job) => PollPending(job);

        Reply PollPending(int? job)
        {
            lock (_gate)
            {
                if (job.HasValue && _pending?.Job != job.Value)
                    return new Reply(job.Value, "", "cancelled", 0);
                var result = _reply;""")
    return _replace(text, """        public void Cancel()
        {
            lock (_gate) { _pending = null; _reply = null; }
        }""", """        public void Cancel() => CancelPending(null);

        /// <summary>Only the owner of the pending job can retire it.</summary>
        public bool CancelJob(int job) => CancelPending(job);

        bool CancelPending(int? job)
        {
            lock (_gate)
            {
                if (_pending == null || job.HasValue && _pending.Job != job.Value) return false;
                _pending = null;
                _reply = null;
                return true;
            }
        }""")


def _godot(text):
    text = _replace(text, """func poll() -> Reply:
	_mutex.lock()
	var result := _reply""", """func poll() -> Reply:
	return _poll_pending(null)


## Null means still pending. A displaced job gets cancelled without touching its successor.
func poll_job(job: int) -> Reply:
	return _poll_pending(job)


func _poll_pending(job: Variant) -> Reply:
	_mutex.lock()
	if job != null and (_pending == null or _pending.job != job):
		_mutex.unlock()
		var lost := Reply.new()
		lost.job = job
		lost.error = "cancelled"
		return lost
	var result := _reply""")
    return _replace(text, """func cancel() -> void:
	_mutex.lock()
	_pending = null
	_reply = null
	_mutex.unlock()""", """func cancel() -> void:
	_cancel_pending(null)


## Only the owner of the pending job can retire it.
func cancel_job(job: int) -> bool:
	return _cancel_pending(job)


func _cancel_pending(job: Variant) -> bool:
	_mutex.lock()
	if _pending == null or (job != null and _pending.job != job):
		_mutex.unlock()
		return false
	_pending = null
	_reply = null
	_mutex.unlock()
	return true""")


def install(files):
    files.update({
        CS: _csharp(files[CS].decode("utf-8")).encode("utf-8"),
        GD: _godot(files[GD].decode("utf-8")).encode("utf-8"),
    })
