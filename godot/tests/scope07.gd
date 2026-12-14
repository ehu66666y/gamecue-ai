extends RefCounted
## Session factory for the isolated fourth-round copy of cadence07.gd.
## The source driver still owns world setup, timing, polling and the three-step check.
const Standard := preload("res://demo/refined_session.gd")
const Responsive := preload("res://demo/responsive_session.gd")
const Scoped := preload("res://demo/scoped_session.gd")


static func create(legacy: bool) -> RefCounted:
	var session: RefCounted
	if legacy:
		session = Standard.new()
	elif "--scoped" in OS.get_cmdline_user_args():
		session = Scoped.new()
	else:
		session = Responsive.new()
	var source := session.get_script() as Script
	print("GAMECUE_SCOPE_ADAPTER ", source.resource_path)
	return session
