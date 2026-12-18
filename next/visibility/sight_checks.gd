extends SceneTree
const Desk := preload("res://beacon_desk.gd")
const Focus := Desk.Focus
const Journal := Focus.Journal
const VIEW := Desk.Forecast.EAST_MASK
var _passed := PackedStringArray()
var _failed := false


func _check(label: String, ok: bool) -> void:
	if not ok:
		push_error(label)
		_failed = true
		return
	_passed.append(label)


func _desk(room: Journal.Session) -> Desk:
	return Desk.new(4, 2, 1, room, 7, 18, 2)


func _east(desk: Desk) -> Dictionary:
	var gate := desk.forecast
	var ticket := gate.begin(7, 2, 10, VIEW)
	if not gate.predict(ticket, 7, 2, 18, 10, PackedFloat32Array([1, 0])):
		push_error("prediction")
		_failed = true
		return {}
	var h := gate.observe(ticket, 7, 2, 18, 11, 11, VIEW, PackedFloat32Array([0, 1]))
	if not gate.current(h, 7, 2, 11, VIEW) or h.response != "look" or h.direction != Journal.EAST:
		push_error("east forecast")
		_failed = true
	return h


func _desk_checks() -> void:
	_check("example", Desk.example() == "look,skip")
	var room := Journal.Session.new(12)
	var desk := _desk(room)
	var h := _east(desk)
	var other := Focus.new(4, 1, 1, room)
	var note := other.observe(11, 3, Journal.SIGHT, Journal.EAST, 2)
	var relay := desk.focus.tell(other, note, 11)
	var peer := desk.focus.read(2, 11)
	_check("relay_is_live", relay > 0 and desk.focus.current(peer, 11) and peer.evidence == relay \
			and peer.response == "look" and peer.direction == h.direction and peer.observed_at == h.observed_at)
	_check("relay_rejected", not desk.can_look(h, 7, 2, 11, VIEW, peer, relay))

	var id := desk.observe_sight(11, 2, Journal.EAST, 2)
	var sight := desk.focus.read(2, 11)
	_check("sight_after_relay", desk.can_look(h, 7, 2, 11, VIEW, sight, id))
	_check("wrong_sequence", not desk.can_look(h, 7, 2, 11, VIEW, sight, relay))
	_check("foreign_user", not desk.can_look(h, 8, 2, 100, VIEW, sight, id) \
			and desk.can_look(h, 7, 2, 11, VIEW, sight, id))
	if desk.can_look(h, 7.0, 2, 11, VIEW, sight, id) or desk.can_look(h, 7, 2, 11, VIEW, sight, float(id)):
		push_error("fractional types accepted as integer IDs")
		_failed = true
	_check("retracted_sight", not desk.focus.retract(id, 11).is_empty() \
			and not desk.can_look(h, 7, 2, 11, VIEW, sight, id))
	var fallback := desk.focus.read(2, 11)
	_check("relay_after_retraction", desk.focus.current(fallback, 11) and fallback.evidence == relay \
			and not desk.can_look(h, 7, 2, 11, VIEW, fallback, id) \
			and not desk.can_look(h, 7, 2, 11, VIEW, fallback, relay))

	desk = _desk(room)
	h = _east(desk)
	id = desk.focus.observe(11, 2, Journal.SIGHT, Journal.EAST, 2)
	_check("unregistered_sight", id > 0 and not desk.can_look(h, 7, 2, 11, VIEW, desk.focus.read(2, 11), id))
	id = desk.observe_sight(11, 2, Journal.NORTH, 3)
	_check("wrong_direction", id > 0 and not desk.can_look(h, 7, 2, 11, VIEW, desk.focus.read(3, 11), id))

	desk = _desk(room)
	id = desk.observe_sight(10, 3, Journal.EAST, 2)
	h = _east(desk)
	sight = desk.focus.read(2, 11)
	_check("wrong_tick", desk.focus.current(sight, 11) and not desk.can_look(h, 7, 2, 11, VIEW, sight, id))

	desk = _desk(room)
	h = _east(desk)
	id = desk.observe_sight(11, 1, Journal.EAST, 2)
	sight = desk.focus.read(2, 11)
	var foreign := _desk(Journal.Session.new(12))
	var same_id := foreign.observe_sight(11, 1, Journal.EAST, 2)
	_check("foreign_sight", same_id == id \
			and not desk.can_look(h, 7, 2, 11, VIEW, foreign.focus.read(2, 11), id))
	_check("sight_expiry", desk.can_look(h, 7, 2, 11, VIEW, sight, id) \
			and desk.forecast.current(h, 7, 2, 12, VIEW) and not desk.can_look(h, 7, 2, 12, VIEW, sight, id))

	desk = _desk(room)
	h = _east(desk)
	id = desk.observe_sight(11, 3, Journal.EAST, 2)
	sight = desk.focus.read(2, 11)
	_check("forecast_expiry", desk.can_look(h, 7, 2, 11, VIEW, sight, id) \
			and desk.focus.current(sight, 13) and not desk.can_look(h, 7, 2, 13, VIEW, sight, id))

	desk = _desk(room)
	h = _east(desk)
	id = desk.observe_sight(11, 3, Journal.EAST, 2)
	sight = desk.focus.read(2, 11)
	for i in range(1, Journal.CAPACITY):
		desk.focus.observe(11, 3, Journal.SOUND, Journal.NORTH, 3)
	relay = desk.focus.tell(other, note, 11)
	peer = desk.focus.read(2, 11)
	_check("ring_reuse", relay == id + Journal.CAPACITY and desk.focus.current(peer, 11) \
			and peer.evidence == relay and not desk.can_look(h, 7, 2, 11, VIEW, peer, relay) \
			and not desk.can_look(h, 7, 2, 11, VIEW, sight, id))


func _reject(label: String, receiver: Focus, sight: Dictionary, source: Focus, id: int) -> void:
	_check(label, id > 0 and receiver.tell(source, id, 100) == 0 and receiver.current(sight, 11))


func _misdirected(label: String, receiver: Focus, sight: Dictionary, source: Focus) -> void:
	_reject(label, receiver, sight, source, source.observe(11, 100, Journal.SIGHT, Journal.EAST, 2))


func _peer_checks() -> void:
	var room := Journal.Session.new(12)
	var receiver := Focus.new(4, 2, 1, room)
	var local := receiver.observe(11, 2, Journal.SIGHT, Journal.EAST, 2)
	var sight := receiver.read(2, 11)
	_reject("self", receiver, sight, receiver, local)
	_misdirected("same_actor", receiver, sight, Focus.new(4, 2, 1, room))
	_misdirected("wrong_world", receiver, sight, Focus.new(5, 1, 1, room))
	_misdirected("wrong_revision", receiver, sight, Focus.new(4, 1, 2, room))
	_misdirected("wrong_session", receiver, sight, Focus.new(4, 1, 1, Journal.Session.new(12)))
	var sender := Focus.new(4, 1, 1, room)
	var withdrawn := sender.observe(11, 100, Journal.SIGHT, Journal.EAST, 2)
	_check("withdrawal", not sender.retract(withdrawn, 11).is_empty())
	_reject("withdrawn_report", receiver, sight, sender, withdrawn)
	var fresh := sender.observe(11, 3, Journal.SIGHT, Journal.NORTH, 3)
	var received := receiver.tell(sender, fresh, 11)
	var preview := receiver.read(3, 11)
	_check("valid_peer", received > 0 and receiver.current(preview, 11) \
			and preview.evidence == received and preview.direction == Journal.NORTH and receiver.current(sight, 11))


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	_desk_checks()
	if args[0] == "current":
		_peer_checks()
	if _failed:
		quit(1)
		return
	var trace := FileAccess.open(args[1], FileAccess.WRITE)
	for label in _passed:
		trace.store_line(label)
	trace.close()
	print("FORECAST_OK")
	quit(0)
