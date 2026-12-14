extends SceneTree
const Planner := preload("res://addons/gamecue_ai/adaptive.gd")
const World := preload("res://demo/cabin_world.gd")
const Host := preload("res://demo/adaptive_session.gd")
const Studio := preload("res://addons/gamecue_ai/studio.gd")
const CTX := {"actor":"mei","revision":1,"choosing":true,
	"targets":[{"id":"red","aliases":["红","red"],"actor_distance":2.0,"player_distance":6.0,"x":5},
	{"id":"blue","aliases":["蓝","blue"],"actor_distance":6.0,"player_distance":2.0,"x":-4}],
	"actions":[{"id":"close","aliases":["门"],"verbs":["关"]},{"id":"exit","aliases":["出去"],"verbs":["出去"]}],
	"conditions":[{"id":"dry","aliases":["等雨停"]}]}
var count := 0
var failures := 0


func _initialize() -> void:
	run.call_deferred()


func check(ok: bool, label: String) -> void:
	count += 1
	if not ok:
		failures += 1
		printerr("FAIL: ",label)


func run() -> void:
	var p := Planner.new()
	check(p.prepare(CTX),"preload")
	for pair in [["红的好了，啊等等，换成蓝的","blue"],["蓝的你留着吧，红的归我","red"],
			["not blue, red please","red"],["拿离你近的那一把","red"],["closest to me","blue"],
			["left","blue"],["blue, actually red","red"]]:
		var row := p.decide(pair[0],CTX)
		check(row.decision=="propose" and row.target==pair[1] and row.requires_confirmation,pair[0]+str(row))
		check(row.stages[0].result=="warm" and p.decide(pair[0],CTX).cache_hit,"preheat + cache")
		row.operations.clear()
		check(not p.decide(pair[0],CTX).operations.is_empty(),"cache copy")
	for text in ["stop, red please","停下，别动","stop, if it rains","取消","no thanks","算了"]:
		check(p.decide(text,CTX).decision=="cancel",text)
	for text in ["他说要红的","明天早上吃什么","if I choose blue","who has the red one?","我没让你拿红的","不要蓝的","“拿红的”","the red or blue","yesterday I took blue"]:
		check(p.decide(text,CTX).decision not in ["review","propose"],text)
	var plan := p.decide("你先别去拿伞了，帮我把门关上，等雨停了再出去",CTX)
	check(plan.target=="close" and plan.operations.size()==3 and plan.operations[0].type=="cancel" and plan.operations[1].type=="propose" and plan.operations[2].condition=="dry" and plan.operations[2].type=="defer",str(plan))
	var changed := CTX.duplicate(true)
	changed.targets[1].actor_distance = 2.0
	check(p.decide("closest to you",changed).decision=="clarify","tie")
	changed.targets[1].actor_distance = 1.0
	check(p.decide("closest to you",changed).target=="blue","geometry")
	changed.revision += 1
	check(not p.decide("closest to you",changed).cache_hit,"revision")
	changed.targets[0].id = "blue"
	check(p.decide("blue",changed).reason=="invalid","duplicate")
	for opts in [{"budget_us":NAN},{"budget_us":-1},{"budget_us":500001},{"cache":1},{"experts":"yes"}]:
		check(p.decide("red",CTX,opts).decision=="ignore","invalid settings")
	check(p.decide("<tag>",CTX).reason=="invalid","markup")
	check(p.decide("r".repeat(257),CTX).reason=="invalid","overflow")
	var phrase := "easiest to reach"
	check(p.decide(phrase,CTX,{"budget_us":0}).reason=="budget","no budget")
	check(p.decide(phrase,CTX,{"experts":false}).reason=="disabled","no experts")
	var vote := {"expert":"a","target":"red","score":0.9}
	for test in [[[vote],{"a":0.8},"consensus"],[[vote],{"a":0.95},"disagreement"],
			[[vote,vote],{"a":0.8,"b":0.8},"untrusted"],[[vote],{},"incomplete"],
			[[vote,{"expert":"b","target":"blue","score":1}],{"a":0.8,"b":0.7},"disagreement"],
			[[{"expert":"a","target":"red","score":INF}],{"a":0.8},"invalid_vote"]]:
		var review := p.decide(phrase,CTX,{"budget_us":500000})
		var result := p.finish(review.ticket,CTX,test[0],test[1])
		check(review.decision=="review" and result.reason==test[2] and result.requires_confirmation==(test[2]=="consensus"),test[2])
		check(p.finish(review.ticket,CTX,[vote],{"a":0.8}).is_empty(),"no reuse")
	var token: int = p.decide(phrase,CTX).ticket
	p.decide("stop",CTX)
	check(p.finish(token,CTX,[vote],{"a":0.8}).is_empty(),"superseded")
	token = p.decide(phrase,CTX).ticket
	changed = CTX.duplicate(true)
	changed.revision += 1
	check(p.finish(token,changed,[vote],{"a":0.8}).reason=="stale","stale")
	token = p.decide(phrase,CTX,{"budget_us":10000}).ticket
	OS.delay_msec(12)
	check(p.finish(token,CTX,[vote],{"a":0.8}).reason=="timeout","deadline")
	var world := World.new()
	root.add_child(world)
	var client := Host.new()
	client.setup(world)
	await world.ask("Bring an umbrella")
	await client.ask("递给我离它近的那一把")
	check(client.can_confirm() and world.current.target=="cabin.blue","live geometry")
	check(Studio._valid(JSON.parse_string(JSON.stringify(client.trace))),"Studio import")
	world.objects["cabin.blue"].position.x += 1
	check(not client.can_confirm(),"moved after preview")
	await client.ask("打住")
	check(not world.moving and world.current.state=="cancelled","cancel")
	await world.ask("Bring an umbrella")
	await client.ask("拿把伸手就够得着的")
	check(not client.can_confirm() and world.current.state=="clarify","no model")
	await client.ask("明天早上吃什么")
	check(client.talk.events().back().fact=="breakfast" and world.current.state=="clarify","aside")
	await client.ask("红的")
	check(client.can_confirm() and world.current.target=="cabin.red","resume")
	for i in 60:
		world.step(1.0/60)
	check(world.inventory.is_empty() and world.body.position.x==world.HOME,"never auto-execute")
	client.close()
	world.queue_free()
	await process_frame
	if "--trace-export" in OS.get_cmdline_user_args():
		await trace_roundtrip()
	print("GAMECUE_ADAPTIVE_TEST ",count," failures=",failures)
	quit(2 if failures else 0)


# Only invoked by the integration runner with isolated user data.
func trace_roundtrip() -> void:
	var before := DirAccess.get_files_at("user://")
	var cabin := preload("res://demo/cabin.tscn").instantiate()
	root.add_child(cabin)
	await process_frame
	await cabin._ask("递给我一把伞")
	await cabin._ask("红的好了，等等，换成蓝的")
	check(cabin.turns.can_confirm() and cabin.w.current.target=="cabin.blue","live preview")
	check(DirAccess.get_files_at("user://")==before,"no automatic export")
	var event := InputEventKey.new()
	event.pressed = true
	event.keycode = KEY_F8
	cabin._input(event)
	var panel := Studio.new()
	root.add_child(panel)
	await process_frame
	var imported := 0
	for name in DirAccess.get_files_at("user://"):
		if name not in before and name.begins_with("gamecue-") and name.ends_with(".local.json"):
			panel._read_file("user://"+name)
			panel.replay()
			check(panel.imported and panel.original.get("target")=="cabin.blue","imported live trace")
			check(panel.comparison.get("target")=="cabin.blue" and panel.comparison.requires_confirmation,"replay")
			imported += 1
	check(imported==1,"single local trace")
	check(cabin.w.current.state=="preview" and cabin.w.inventory.is_empty(),"replay has no effect")
	check(not cabin.experimental_turns and panel.original.policy == "refined", "standard by default")
	cabin._open_menu()
	var popup: PopupMenu = cabin.menu.get_popup()
	check(not popup.is_item_checked(popup.get_item_index(6)), "experimental opt-in")
	cabin._menu(6)
	check(cabin.experimental_turns and not cabin.turns.can_confirm(), "policy switch cancels old preview")
	cabin._confirm()
	check(not cabin.w.moving and cabin.w.inventory.is_empty(), "stale click after policy switch")
	await cabin._ask("Bring an umbrella")
	await cabin._ask("Red, wait, switch to blue")
	check(cabin.turns.can_confirm() and cabin.w.current.target == "cabin.blue", "experimental preview")
	cabin._input(event)
	var opts := 0
	for name in DirAccess.get_files_at("user://"):
		if name not in before and name.ends_with(".local.json"):
			panel._read_file("user://"+name)
			if panel.original.get("policy") == "responsive":
				opts += 1
				check(panel.experimental.button_pressed, "F8 captures policy")
				panel.experimental.button_pressed = false
				check(panel.comparison.policy == "refined" and panel.original.policy == "responsive", "direct comparison")
	check(opts == 1, "one experimental export")
	cabin._menu(6)
	check(not cabin.experimental_turns and not cabin.turns.can_confirm(), "return to standard drops the preview")
	cabin._menu(7)
	await cabin._ask("Bring an umbrella")
	await cabin._ask("Give me the one by your feet")
	check(cabin.scoped_turns and not cabin.experimental_turns and cabin.turns.can_confirm(), "scoped preview")
	cabin._input(event)
	var scoped_traces := 0
	for name in DirAccess.get_files_at("user://"):
		if name not in before and name.ends_with(".local.json"):
			panel._read_file("user://"+name)
			if panel.original.get("policy") == "scoped":
				scoped_traces += 1
				panel.replay()
				check(panel.scoped.button_pressed and panel.comparison.policy == "scoped", "scoped round trip")
				panel.experimental.button_pressed = true
				check(not panel.scoped.button_pressed and panel.comparison.policy == "responsive", "policies mutually exclusive")
	check(scoped_traces == 1, "one scoped trace")
	cabin._menu(6)
	check(cabin.experimental_turns and not cabin.scoped_turns and not cabin.turns.can_confirm(), "switch revokes scoped offer")
	cabin._menu(8)
	await cabin._ask("Bring an umbrella")
	await cabin._ask("拿你手边那一把")
	check(cabin.grounded_turns and not cabin.experimental_turns and not cabin.scoped_turns, "one live policy")
	check(cabin.turns.can_confirm() and cabin.w.current.target=="cabin.blue", "grounded live preview")
	cabin._input(event)
	var traces := 0
	for name in DirAccess.get_files_at("user://"):
		if name not in before and name.ends_with(".local.json"):
			panel._read_file("user://"+name)
			if panel.original.get("policy") == "grounded":
				traces += 1
				panel.replay()
				check(panel.grounded.button_pressed and panel.comparison.policy=="grounded", "grounded round trip")
				check(panel.comparison.target=="cabin.blue" and panel.comparison.requires_confirmation, "grounded replay")
				panel.scoped.button_pressed = true
				check(not panel.grounded.button_pressed and panel.comparison.policy=="scoped", "grounded deselected")
	check(traces==1, "one grounded trace")
	cabin.controls.go.button_down.emit()
	cabin.input.text_changed.emit("Actually")
	cabin.input.text_changed.emit("")
	cabin.controls.go.pressed.emit()
	check(not cabin.turns.can_confirm() and cabin.w.current.state=="clarify", "erase cannot restore consent")
	await cabin._ask("Red")
	cabin.controls.go.button_down.emit()
	await cabin._ask("No, make it blue")
	cabin.controls.go.pressed.emit()
	check(cabin.turns.can_confirm() and cabin.w.current.get("target")=="cabin.blue", "old press after correction")
	cabin._menu(8)
	check(not cabin.grounded_turns and not cabin.turns.can_confirm(), "return to standard revokes grounded offer")
	panel.queue_free()
	cabin.queue_free()
	await process_frame
