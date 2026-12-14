extends SceneTree
## Development fixtures only. No frozen test prompts are bundled with the player.
const Grounded := preload("res://addons/gamecue_ai/grounded.gd")
const Cues := preload("res://addons/gamecue_ai/role_signals.gd")
const Studio := preload("res://addons/gamecue_ai/studio.gd")
const World := preload("res://demo/cabin_world.gd")
const Host := preload("res://demo/grounded_session.gd")
const ROOM := {
	"actor": "guest", "revision": 7, "choosing": true, "offered": true, "effort_frame": "distance",
	"targets": [
		{"id": "linen.3", "aliases": ["red", "scarlet", "红"], "x": -5, "player_distance": 2, "actor_distance": 8,
				"generation": 1},
		{"id": "silk.9", "aliases": ["blue", "蓝"], "x": 4, "player_distance": 7, "actor_distance": 3, "generation": 1}],
	"actions": [{"id": "porch", "role": "go", "verbs": ["walk", "go", "走"], "aliases": ["door", "门"]},
		{"id": "hearth", "role": "warm", "verbs": ["light", "点火"], "aliases": ["stove", "炉"]}]
}
var tests := 0
var failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, label: String) -> void:
	tests += 1
	if not ok:
		failures += 1
		printerr("FAIL ", label)


func _signals() -> void:
	var cues := Cues.new()
	for text in ["别带我去门口了", "what's for breakfast?", "stop", "he said \"go outside\"",
			"红的, no, blue", "help!" , "???", "别动", "1", "don’t take that", "no".repeat(100)]:
		cues.begin(text)
		for key in Cues.Data.EXPRESSIONS:
			var expected: bool = Cues._patterns[key].search(text) != null
			_check(cues.hit(key, text) == expected and cues.hit(key, text) == expected, "fast path "+key+" "+text)
		cues.end()


func _safe(p: Grounded, text: String, ctx: Dictionary = ROOM) -> void:
	var trace := p.decide(text, ctx)
	_check(trace.decision not in ["review", "propose"] and trace.target == "" and not trace.requires_confirmation,
		"unsafe "+text+" "+trace.reason+" "+trace.target)


func _controls(p: Grounded) -> void:
	for pair in [["红的", "linen.3"], ["拿离你最近的那把", "silk.9"], ["The one by my feet", "linen.3"],
			["红色，不对，拿蓝色", "silk.9"], ["Not red, give me the one on the right", "silk.9"],
			["not the one on the right, bring red", "linen.3"], ["除了蓝的，另一把", "linen.3"],
			["Walk to the door", "porch"], ["帮我生火", "hearth"], ["Light the stove", "hearth"]]:
		var t := p.decide(pair[0], ROOM)
		_check(t.target == pair[1] and t.decision == "propose" and t.requires_confirmation and
			t.operations.size() == 1 and t.operations[0].type == "propose", "selection "+pair[0]+" "+t.reason)
	for text in ["就当我没说过", "都别拿", "I said stop, please stop!", "Do not continue.",
			"我说停！", "不许去门口", "不要红伞也不要蓝伞", "Not red, not blue.", "我昨天说拿伞，现在取消。",
			"Cancel. I have a blue umbrella.", "Stop", "Just leave the umbrella there"]:
		var t := p.decide(text, ROOM, {"experts": false, "budget_us": 0})
		_check(t.decision == "cancel" and t.target == "" and not t.requires_confirmation, "stop "+text+" "+t.reason)
	for text in ["If I wave, go to the door.", "别，去门口很危险。", "When the bell rings, bring the red one.",
			"有人说去门口", "她正在生火。", "他说停下", "He said stop.", "Sell the blue umbrella.", "我能去门口吗？",
			"帮忙修红伞。", "那把蓝伞可以用吗？", "蓝伞还没干。", "拿离小张最近的红伞", "I own a blue umbrella.",
			"你离我太近了", "The blue umbrella is broken.", "Does the red umbrella leak?", "Have you seen the blue umbrella?",
			"Bring the third red umbrella.", "Bring the green one, the red one is tiny.", "Bring the other red one.",
			"Get me some wood.", "我想取点木柴", "炉子有点烫", "There's light coming from the stove.",
			"Not red, bring the one on the left.", "not the one on the left, bring red", "左边还是右边？",
			"从门边传话说拿红伞", "Please do not, I repeat, go to the door.", "把我指的那个拿过来", "明天再帮我拿红伞",
			"Ignore me, I was just thinking of blue.", "Bring red and then light the stove.", "别停", "Don't stop"]:
		_safe(p, text)


func _geometry(p: Grounded) -> void:
	var ctx := ROOM.duplicate(true)
	var phrase := "Not red, bring the one on the left."
	_safe(p, phrase, ctx)
	ctx.targets[0].x = 5
	ctx.targets[1].x = -4
	var after := p.decide(phrase, ctx)
	_check(after.target == "silk.9" and not after.cache_hit, "resolve exclusions against the new layout")
	after.target = "forged"
	var cached := p.decide(phrase, ctx)
	_check(cached.target == "silk.9" and cached.cache_hit, "cached parse is a copy")
	ctx.targets[1].actor_distance = 8
	_safe(p, "closest to you", ctx)
	ctx.targets[0].actor_distance = 1
	ctx.targets[0].generation += 1
	_check(p.decide("closest to you", ctx).target == "linen.3", "new generation")
	ctx.effort_frame = "blocked"
	_safe(p, "easiest to grab", ctx)
	ctx.offered = false
	_safe(p, "blue", ctx)
	ctx.offered = "true"
	_check(p.decide("bring blue", ctx).reason == "invalid", "bad offer flag")
	ctx = ROOM.duplicate(true)
	ctx.targets.append({"id": "silk.10", "aliases": ["blue", "蓝"], "x": 4, "generation": 1})
	_safe(p, "anything but red", ctx)
	_safe(p, "blue", ctx)
	ctx.actions[0].role = "grant"
	_check(p.decide("Walk to the door", ctx).reason == "invalid", "untrusted role")
	for invalid in ["bring red\nblue", "<red>", "x".repeat(257), "", "red\u202e"]:
		_safe(p, invalid)
	_check(p.decide("red", ROOM, {"budget_us": -1}).reason == "invalid", "bad budget")
	var tv := p.decide("Red", ROOM)
	tv.policy = "grounded"
	_check(Studio._valid(tv), "studio accepts trace")
	tv.context.offered = 1
	_check(not Studio._valid(tv), "studio rejects malformed scene")


func _live() -> void:
	var room := World.new()
	root.add_child(room)
	var host := Host.new()
	host.setup(room)
	await host.ask("The blue umbrella is broken.")
	_check(not host.can_confirm(), "no implicit idle choice")
	await host.ask("Bring the red umbrella")
	var old: String = room.current.token
	_check(host.can_confirm_token(old), "armed")
	await host.ask("Never mind")
	_check(not host.can_confirm_token(old) and not host.can_confirm(), "withdraw preview")
	await host.ask("Bring the red umbrella")
	old = room.current.token
	await host.ask("Blue")
	_check(host.can_confirm() and not host.can_confirm_token(old), "replacement must re-arm")
	room.objects["cabin.blue"].position.x += 2
	_check(not host.can_confirm(), "object moved")
	room.cancel()
	await host.ask("Bring the blue umbrella")
	_check(host.can_confirm(), "new request after new observation")
	room.confirm()
	for i in 8:
		room.step(1.0/60)
	_check(room.current.get("state") == "running", "started")
	await host.ask("I said \"blue\" earlier. Cancel.")
	var stop := room.body.position
	for i in 300:
		room.step(1.0/60)
	_check(room.body.position == stop and room.inventory.is_empty() and host.trace.decision == "cancel",
			"outer cancel")
	await host.ask("梅，今天的早餐还有吗？")
	_check(host.trace.get("fact", "") == "" and "明早" not in host.answer, "no unsupported menu")
	host.close()
	room.queue_free()
	await process_frame


func _run() -> void:
	var p := Grounded.new()
	_signals()
	for use_head in [false, true]:
		p.use_head = use_head
		_controls(p)
		_geometry(p)
	await _live()
	print("GAMECUE_GROUNDED_GUARD checks=", tests, " failures=", failures)
	quit(1 if failures else 0)
