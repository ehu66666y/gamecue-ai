extends "res://demo/grounded_session.gd"
## Keep the ticket revocation and live-context checks from Grounded.
const SceneTurns := preload("res://addons/gamecue_ai/scene_turns.gd")


func _init() -> void:
	super()
	planner = SceneTurns.new()
