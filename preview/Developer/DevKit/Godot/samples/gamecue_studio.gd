extends Control
## Two standalone playable examples. Each can also be opened by itself.
const Lane := preload("res://samples/lantern_shop.tscn")
const Mix := preload("res://samples/night_mix.tscn")
var _lane
var _mix
var _busy := false


func _ready() -> void:
	_lane = Lane.instantiate()
	_lane.hosted = true
	_lane.chinese_ui = not OS.get_cmdline_user_args().has("--english")
	_lane.switch_requested.connect(_switch)
	add_child(_lane)
	if OS.get_cmdline_user_args().has("--night-mix"):
		_switch()
	# @audit


func _stop_active() -> void:
	if _lane.visible:
		_lane.action("stop")
		_lane._leave_buttons()
	elif _mix != null:
		_mix.cancel.pressed.emit()


func _notification(what: int) -> void:
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_APPLICATION_PAUSED] and is_node_ready():
		_stop_active()


func _switch() -> void:
	if _busy:
		return
	_busy = true
	# Invalidate first, including a key-down followed by a late button release.
	_stop_active()
	_change_desk.call_deferred()


func _change_desk() -> void:
	if not is_inside_tree():
		return
	var from_lane: bool = _lane.visible
	if from_lane and _mix == null:
		_mix = Mix.instantiate()
		_mix.hosted = true
		_mix.chinese_ui = _lane.chinese_ui
		_mix.switch_requested.connect(_switch)
		add_child(_mix)
	var source: Control = _lane if from_lane else _mix
	var destination: Control = _mix if from_lane else _lane
	var focus := get_viewport().gui_get_focus_owner()
	if focus != null:
		focus.release_focus()
	source.hide()
	source.process_mode = Node.PROCESS_MODE_DISABLED
	if from_lane:
		if _mix.chinese_ui != _lane.chinese_ui:
			_mix.language.pressed.emit()
	else:
		if _lane.chinese_ui != _mix.chinese_ui:
			_lane.action("language")
	destination.process_mode = Node.PROCESS_MODE_INHERIT
	destination.show()
	_busy = false


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and event.keycode == KEY_F2 and not event.echo:
		get_viewport().set_input_as_handled()
		_switch()
