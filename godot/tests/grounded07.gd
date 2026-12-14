extends RefCounted
## The previous driver owns every frame, observation, timeout and measurement.
## Change the adapter or remove only its learned speech role hint.
const Grounded := preload("res://demo/grounded_session.gd")
const Scoped := preload("res://demo/scoped_session.gd")


static func create(legacy: bool) -> RefCounted:
	if legacy:
		print("GAMECUE_TURN_ADAPTER scoped")
		return Scoped.new()
	var host := Grounded.new()
	host.planner.use_head = "--rules" not in OS.get_cmdline_user_args()
	print("GAMECUE_TURN_ADAPTER ", "grounded" if host.planner.use_head else "rules")
	return host
