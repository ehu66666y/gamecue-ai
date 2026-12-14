extends "res://demo/responsive_session.gd"
## Room-specific capabilities stay here. No planner treats opening a door
## as a synonym for walking to it.
const Scoped := preload("res://addons/gamecue_ai/scope.gd")


func _init() -> void:
	super()
	var current := Scoped.new()
	current.load_profile()
	planner = current


func _context(choosing: bool) -> Dictionary:
	var ctx := super._context(choosing)
	if not planner is Scoped:
		return ctx
	# The two objects share a flat floor in this demo. A level with obstacles
	# must supply its own accessibility check instead of assuming equal costs.
	ctx.effort_frame = "blocked" if w.locked or w.crate else "distance"
	for action in ctx.actions:
		if action.id == "exit":
			action.aliases = action.aliases + ["way out"]
			action.unsupported = ["open","opening","unlock","close","shut","开门","开下门","开个门","门打开","打开","关门","上锁","解锁","把门开"]
	return ctx


func ask(text: String, client: Node = null) -> void:
	await super.ask(text, client)
	if trace.get("input") != text or not planner is Scoped:
		return
	if trace.get("reason") == "unsupported_verb":
		answer = "I can walk to the door, but I can't open it." if w.en else "我能走到门口，还不能替你开门。"
	elif trace.get("reason") == "route_blocked":
		answer = "The path may be blocked. Which umbrella should I try?" if w.en else "有一边可能走不通，你想让我试哪把？"
