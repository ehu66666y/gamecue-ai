extends RefCounted
## Place both forecast scripts at res:// alongside the DevKit's addons folder.
const Forecast := preload("res://observation_forecast.gd")
const Focus := preload("res://addons/gamecue_reader/coop/evidence/attention.gd")
const Journal := Focus.Journal

var forecast: Forecast
var focus: Focus
var _direct_sight := PackedInt32Array()


func _init(world: Variant, actor: Variant, revision: Variant, room: Variant,
		user: Variant, space: Variant, width: Variant) -> void:
	forecast = Forecast.new(user, actor, space, width)
	focus = Focus.new(world, actor, revision, room)
	_direct_sight.resize(Journal.CAPACITY)


## Call only for a sight the host independently verified for this actor.
## A relayed clue also says "look", but never receives a slot here.
func observe_sight(tick: Variant, ttl: Variant, direction: Variant, category: Variant) -> int:
	var id := focus.observe(tick, ttl, Journal.SIGHT, direction, category)
	if id > 0:
		_direct_sight[(id - 1) % Journal.CAPACITY] = id
	return id


func can_look(hint: Variant, user: Variant, actor: Variant, now: Variant, visible: Variant,
		sight: Variant, direct_sight_id: Variant) -> bool:
	return forecast.current(hint, user, actor, now, visible) and hint.response == "look" \
			and direct_sight_id is int and direct_sight_id > 0 \
			and _direct_sight[(direct_sight_id - 1) % Journal.CAPACITY] == direct_sight_id \
			and focus.current(sight, now) and sight.evidence == direct_sight_id \
			and sight.response == "look" and sight.observed_at == hint.observed_at \
			and sight.direction == hint.direction


## Synthetic inputs only. The host already saw the east lamp at tick 11.
static func example() -> String:
	var desk := new(4, 2, 1, Journal.Session.new(12), 7, 18, 2)
	var gate: Forecast = desk.forecast
	var view := Forecast.NORTH_MASK | Forecast.EAST_MASK
	var ticket := gate.begin(7, 2, 10, view)
	if ticket.is_empty() or not gate.predict(ticket, 7, 2, 18, 10, PackedFloat32Array([1, 0, 0, 1])):
		return "skip"
	var id: int = desk.observe_sight(11, 2, Journal.EAST, 2)
	var sight: Dictionary = desk.focus.read(2, 11)
	var hint := gate.observe(ticket, 7, 2, 18, 11, 11, view, PackedFloat32Array([1, 0, 1, 0]))
	var before: bool = desk.can_look(hint, 7, 2, 11, view, sight, id)
	desk.focus.retract(id, 11)
	var after: bool = desk.can_look(hint, 7, 2, 11, view, sight, id)
	gate.revoke(ticket, 7, 2)
	gate.close()
	return ("look" if before else "skip") + "," + ("look" if after else "skip")
