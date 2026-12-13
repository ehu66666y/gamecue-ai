@tool
extends EditorPlugin

const AUTOLOAD := "GameCueAI"
const ENTRY := "res://addons/gamecue_ai/client.gd"


func _enter_tree() -> void:
	# A project can arrive with the plugin enabled but no autoload yet.
	# _enable_plugin only runs when the user toggles it in the editor.
	var existing: String = ProjectSettings.get_setting("autoload/" + AUTOLOAD, "")
	if existing.is_empty():
		add_autoload_singleton(AUTOLOAD, ENTRY)
		if ProjectSettings.save() != OK:
			push_error("Save project settings to keep the GameCueAI autoload.")
	elif existing.trim_prefix("*") != ENTRY:
		push_error("GameCueAI is already in use. The existing autoload was left untouched.")


func _disable_plugin() -> void:
	var current: String = ProjectSettings.get_setting("autoload/" + AUTOLOAD, "")
	if current.trim_prefix("*") == ENTRY:
		remove_autoload_singleton(AUTOLOAD)
