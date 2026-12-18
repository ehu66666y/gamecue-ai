extends SceneTree
## Explicit model selection in the real shop. The fixture can never operate a game action.

const Shop := preload("res://samples/lantern_shop.gd")
const Scene := preload("res://samples/lantern_shop.tscn")
var checks := 0
var shop: Shop
var port: int


func _initialize() -> void:
	port = int(OS.get_cmdline_user_args()[0])
	_run.call_deferred()


func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		push_error(label)
		quit(2)


func start(model: String) -> void:
	shop = Scene.instantiate()
	check(not shop.use_local_server and shop.local_model == "" and shop.local_port == 0, "default offline")
	shop.use_local_server = true
	shop.local_model = model
	shop.local_port = port
	root.add_child(shop)
	await process_frame
	check(shop.server_selected, "selection")


func finish() -> void:
	shop.queue_free()
	await process_frame
	await process_frame


func say(line: String, end: String) -> void:
	var limit := Time.get_ticks_msec() + 1500
	while not shop.worker.ready and Time.get_ticks_msec() < limit:
		await process_frame
	check(shop.worker.ready, "ready")
	shop.action(line)
	check(shop.talking and shop._job > 0, "input starts dialogue")
	limit = Time.get_ticks_msec() + 2900
	while (shop.phase != end or (end == "lifting" and shop.weight <= 0.35)) and Time.get_ticks_msec() < limit:
		await process_frame
	check(shop.phase == end, "wanted " + end + " got " + shop.phase)
	shop._history()


func _run() -> void:
	var gui := DisplayServer.get_name() != "headless"
	await start("..")
	check(shop.unavailable == "config" and not shop._started_worker, "invalid config")
	shop.action("0")
	check(shop.talking and shop.phase == "missing", "no silent switch of providers")
	await finish()
	await start("test/fixture")
	await say("1", "still")
	check(shop.memory_count == 1 and shop.week_count == int(gui) and shop.weight == 0.0, "still decision")
	check(shop.recent[0].kind == "none" and shop.recent[0].beat == "welcome", "still history")
	shop.action("save")
	check(shop.notice == "saved", "saved")
	await finish()
	await start("test/fixture")
	shop.action("load")
	check(shop.notice == "loaded" and shop.memory_count == 1 and shop.week_count == int(gui), "restored")
	await create_timer(2.0).timeout
	await say("3", "raised" if gui else "lifting")
	check(shop.week_count == 2 * int(gui) and shop.memory_count == 1 + int(gui) and shop.weight > 0.0, "lift")
	check(shop.recent[0].kind == ("played" if gui else "none"), "lift history")
	shop.action("clear")
	check(shop.week_count == 0 and shop.weight == 0.0, "reset")
	await say("2", "invalid")
	check(shop.week_count == 0 and shop.weight == 0.0 and shop.talking, "out of set")
	shop.action("clear")
	shop.action("0")
	check(shop.talking and shop._job > 0, "issued")
	await create_timer(0.15).timeout
	check(shop.phase == "waiting" and shop.talking and shop.age_ms > 0, "waiting off-thread")
	shop.action("stop")
	await create_timer(1.2).timeout
	check(shop.week_count == 0 and shop.memory_count == 0 and shop.weight == 0.0 and shop.phase == "stopped",
		"late proposal survived")
	await finish()
	print("ADAPTER_OK ",checks)
	quit()
