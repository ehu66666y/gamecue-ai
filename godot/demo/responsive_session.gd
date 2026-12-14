extends "res://demo/refined_session.gd"
## The optional worker replays evidence only. The current room still owns the
## receipt, the live context and the final interaction.
const TurnGuard := preload("res://addons/gamecue_ai/turn_guard.gd")
const ReviewCache := preload("res://addons/gamecue_ai/review_cache.gd")
var evidence := ReviewCache.new()
var _bound: Node
var _revision := 0
var _endorsed := ""
var _provider := ""


func _init() -> void:
	var current := TurnGuard.new()
	current.load_profile()
	planner = current
	worker = evidence
	evidence.live_scope = _live_scope


func _live_scope() -> Dictionary:
	return _context(true)


func _identity(client: Node) -> String:
	if not is_instance_valid(client) or client.bundle_status.state != "ready":
		return ""
	return JSON.stringify([client.get_instance_id(), client.bundle_status, _revision], "", true, true).sha256_text()


func _reset_evidence() -> void:
	evidence.invalidate()
	_warming_anchors = false
	warming = _prefill._worker.is_started()


func _bind(client: Node) -> void:
	var identity := _identity(client)
	if evidence.model_scope != identity:
		_reset_evidence()
		evidence.bind_model(identity)
	_bound = client


func can_confirm() -> bool:
	if not super.can_confirm():
		return false
	return w.current.token != _endorsed or (_provider != "" and _identity(_bound) == _provider)


## Call before an in-place provider or calibration change that keeps the
## same client, tier and bundle manifest.
func invalidate_reviews() -> void:
	_revision += 1
	clear()
	_reset_evidence()
	evidence.bind_model("")
	if w != null and w.current.get("state") == "preview" and w.current.token == _endorsed:
		w.cancel()


func setup(world: World) -> void:
	_reset_evidence()
	_endorsed = ""
	_provider = ""
	super.setup(world)


func prewarm(client: Node) -> bool:
	if _tried or review != "":
		return false
	_bind(client)
	return super.prewarm(client)


func ask(text: String, client: Node = null) -> void:
	_bind(client)
	evidence.enabled = options.get("cache", true) == true
	if not evidence.enabled:
		_reset_evidence()
	await super.ask(text, client)
	if _job >= 0 and evidence.immediate():
		poll()


func _resolve(record: Dictionary) -> void:
	if _identity(_bound) != evidence.model_scope:
		evidence.bind_model("")
		record = {"ticket":record.ticket}
	super._resolve(record)
	if w.current.get("state") == "preview" and trace.get("reason") == "consensus" and can_confirm():
		_endorsed = w.current.token
		_provider = evidence.model_scope
		evidence.accept(trace)
