extends "res://addons/gamecue_ai/adaptive_review.gd"
## Session-local evidence for identical requests. Only an accepted live vote
## may be remembered. Never cache a preview, an authorization or a world token.
const LIMIT := 8
const TTL_US := 30000000
var enabled := true
var model_scope := ""
var live_scope: Callable
var _entries := {}
var _inflight_key := ""
var _delivered := {}
var _hit := {}


func invalidate() -> void:
	cancel()
	_entries.clear()


func bind_model(identity: String) -> void:
	if model_scope != identity:
		invalidate()
		model_scope = identity
		_anchor_key = ""
		_anchors = []


func _fingerprint(text: String, target: String, prompt: String, labels: Array, tier: String, decoder: bool) -> String:
	if not enabled or model_scope.is_empty() or not live_scope.is_valid():
		return ""
	var scope: Dictionary = live_scope.call()
	if scope.is_empty():
		return ""
	return JSON.stringify([model_scope, scope, text, target, prompt, labels, tier, decoder], "", true, true).sha256_text()


func begin(ticket: int, text: String, target: String, prompt: String, labels: Array, model_key: String, remaining_us: int, decoder: bool, warm := false) -> bool:
	if _thread.is_started() or not _hit.is_empty() or remaining_us <= 0 or remaining_us > 2000000 or ticket < 0:
		return false
	var start := Time.get_ticks_usec()
	_delivered.clear()
	_inflight_key = "" if warm or ticket == 0 else _fingerprint(text, target, prompt, labels, model_key, decoder)
	if _entries.has(_inflight_key):
		var item: Dictionary = _entries[_inflight_key]
		var now := Time.get_ticks_usec()
		if now < item.expires and now - start < remaining_us:
			_until = start + remaining_us
			_hit = {"ticket":ticket, "votes":item.votes.duplicate(true), "calibration":item.calibration.duplicate(true),
				"stages":[{"stage":"review_cache", "result":"hit", "us":now-start}]}
			_inflight_key = ""
			return true
		_entries.erase(_inflight_key)
	var left := remaining_us - (Time.get_ticks_usec() - start)
	if not super.begin(ticket, text, target, prompt, labels, model_key, left, decoder, warm):
		_inflight_key = ""
		return false
	return true


func immediate() -> bool:
	return not _hit.is_empty()


func poll() -> Dictionary:
	if immediate():
		var result := _hit
		_hit = {}
		return result if Time.get_ticks_usec() < _until else {"ticket":result.ticket, "timeout":true}
	# The base worker calls cancel() as it joins. Capture the key first.
	var key := _inflight_key
	var record := super.poll()
	if key != "" and not record.get("votes", []).is_empty():
		_delivered = {"key":key, "ticket":record.ticket, "votes":record.votes.duplicate(true),
			"calibration":record.calibration.duplicate(true)}
	return record


func accept(trace: Dictionary) -> void:
	var candidate := _delivered
	_delivered = {}
	if candidate.is_empty() or not enabled or candidate.ticket != trace.get("ticket"):
		return
	if trace.get("reason") != "consensus" or trace.get("decision") != "propose" or not trace.get("requires_confirmation", false):
		return
	for vote in candidate.votes:
		if vote.target != trace.target:
			return
		vote.us = 0
	if _entries.size() >= LIMIT:
		_entries.erase(_entries.keys().front())
	_entries[candidate.key] = {"votes":candidate.votes, "calibration":candidate.calibration,
		"expires":Time.get_ticks_usec() + TTL_US}


func cancel() -> void:
	super.cancel()
	_inflight_key = ""
	_delivered = {}
	_hit = {}


func close() -> void:
	invalidate()
	super.close()
	live_scope = Callable()
