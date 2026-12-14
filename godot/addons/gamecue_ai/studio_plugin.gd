@tool
extends "res://addons/gamecue_ai/plugin.gd"

const Studio := preload("res://addons/gamecue_ai/studio.gd")
var _studio: Control


func _enter_tree() -> void:
	super._enter_tree()
	_studio = Studio.new()
	add_control_to_bottom_panel(_studio, "GameCue Studio")


func _exit_tree() -> void:
	if is_instance_valid(_studio):
		remove_control_from_bottom_panel(_studio)
		_studio.queue_free()
