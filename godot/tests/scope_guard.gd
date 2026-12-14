extends SceneTree
const World := preload("res://demo/cabin_world.gd")
const Host := preload("res://demo/scoped_session.gd")
var world := World.new()
var host := Host.new()
var failures := 0
var checks := 0


func check(ok: bool, line: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL ", line, " / ", host.trace.get("decision"), " ", host.trace.get("reason"), " ", host.trace.get("target"))


func _initialize() -> void:
	run.call_deferred()


func offer(loft := false) -> void:
	check(world.restore({"version":1,"variant":loft,"wet":true,"lit":false,"inventory":[],"locked":false,"crate":false}), "restore")
	host.setup(world)
	await world.ask("Bring an umbrella")
	check(world.current.get("state") == "clarify", "offer")


func run() -> void:
	root.add_child(world)
	await physics_frame
	for phrase in ["别给我拿了，车已经来了","我刚才的要求撤回吧","伞先别送过来了","I won't need that one.","Forget I asked for it","I know it's easy for you, but I don't need one.", "我以前有一把，不用了"]:
		await offer()
		await host.ask("Blue")
		check(host.can_confirm(), "first preview")
		var previous: String = world.current.token
		await host.ask(phrase)
		check(not host.can_confirm() and world.current.state == "cancelled", phrase)
		check(world.book.confirm(world.DEMO, previous, world.tick, world.guard).get("state") != "running", "invalid receipt")
	for phrase in ["他说过，给我蓝色的","昨天听到两个人在争谁去门口","朋友平时总说拿你顺手那把","My friend shouted, pass me the red one", "She asked me to fetch blue", "If I said bring red, what would happen?", "What's the nearest umbrella called?", "Do not switch to blue", "别换成红色", "I used to have a red umbrella"]:
		await offer()
		await host.ask(phrase)
		check(not host.can_confirm() and host.review == "", phrase)
	for phrase in ["Open the door please", "帮我开下门", "Please unlock the door"]:
		await offer()
		await host.ask(phrase)
		check(host.trace.reason == "unsupported_verb" and not host.can_confirm(), phrase)
	for loft in [true,false]:
		for phrase in ["Take the one by your feet", "从你的位置拿最省力的那把", "Grab whichever saves you the most steps"]:
			await offer(loft)
			await host.ask(phrase)
			check(host.can_confirm() and world.current.target == ("loft.red" if loft else "cabin.blue"), phrase)
			check(not host.trace.get("votes",[]).size(), "host metric only")
			world.crate = true
			check(not host.can_confirm(), "revoke on barrier")
		for phrase in ["拿我脚边的", "Give me the closest one to me", "I know it's easier by you but I want the far one from you"]:
			await offer(loft)
			await host.ask(phrase)
			check(host.can_confirm() and world.current.target == ("loft.blue" if loft else "cabin.red"), phrase)
	for phrase in ["Red please, I meant blue", "我要红色，换成蓝的", "Anything but red, give me blue"]:
		await offer()
		await host.ask(phrase)
		check(host.can_confirm() and world.current.target == "cabin.blue", phrase)
	await offer()
	world.crate = true
	await host.ask("Grab whichever saves you the most steps")
	check(not host.can_confirm() and host.trace.reason == "route_blocked", "blocked path")
	await offer()
	var ctx := host._context(true)
	ctx.targets[0].actor_distance = ctx.targets[1].actor_distance
	check(host.planner.decide("Choose the one closest to you", ctx).decision == "clarify", "equal distances")
	ctx = host._context(true)
	ctx.erase("effort_frame")
	var trace := host.planner.decide("Grab whichever saves you the most steps", ctx, host.options)
	check(trace.decision == "review", "no authorized shortcut")
	ctx.revision += 1
	check(host.planner.finish(trace.ticket, ctx, [], {}).get("reason") == "stale", "stale async")
	check(not world.moving and world.inventory.is_empty() and not world.lit, "no side effects")
	host.close()
	world.queue_free()
	await process_frame
	print("GAMECUE_SCOPE_GUARD checks=", checks, " failures=", failures)
	quit(1 if failures else 0)
