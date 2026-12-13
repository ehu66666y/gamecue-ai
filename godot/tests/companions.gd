extends SceneTree
const Host := preload("res://demo/room_turns.gd")
const World := preload("res://demo/cabin_world.gd")
const Delivery := preload("res://demo/delivery.gd")
const Talk := preload("res://addons/gamecue_ai/side_dialogue.gd")
const Policy := preload("res://addons/gamecue_ai/approach.gd")
const Space := preload("res://addons/gamecue_ai/spatial_choice.gd")
var checks := 0
var failures := 0
var effects := 0


func check(value: bool, message: String) -> void:
	checks += 1
	if not value:
		failures += 1
		printerr("FAIL: ", message)


func _initialize() -> void:
	run.call_deferred()


func _give(_row: Dictionary) -> bool:
	effects += 1
	return true


func run() -> void:
	var w := World.new()
	root.add_child(w)
	await physics_frame
	var h := Host.new()
	h.setup(w)
	var t := h.talk
	var pack: Dictionary = h._pack.duplicate(true)
	var other := Talk.new()
	check(other.configure(pack,1),"EN catalog")
	pack.facts[0].answers[1] = "different menu"
	check("Millet" in other.turn("What’s for breakfast tomorrow?","scene").text,"immutable answers")
	check(t.turn("去","room").choice == "go" and t.turn("不去","gate").choice == "stay","complete choices")
	check(t.turn("去？","gate").route == "clarify" and t.turn("去不去？","gate").route == "clarify","question never means yes")
	check(t.turn("go!","gate",false).route == "clarify","no active prompt")
	check(t.turn("停下，明早吃啥","gate").route == "cancel","stop priority")
	check(t.turn("noodles","gate").route == "unrelated","no substring choice")
	check(t.turn("去，明早吃什么？","gate").route == "unrelated","mixed intent cannot select")
	var early := t.turn("明早吃点啥","gate",true,"rank")
	check(early.source == "pending","asynchronous retrieval")
	check(t.complete(early.turn,"go").source == "rejected","out-of-domain model ID")
	check(t.complete(early.turn,"breakfast").is_empty(),"one reply per turn")
	early = t.turn("any ideas","room",true,"text")
	check(t.complete(early.turn,"go").route == "unrelated","free-form output cannot change route")
	early = t.turn("any ideas","room",true,"text")
	t.turn("cancel","room")
	check(t.complete(early.turn,"unrelated").is_empty(),"cancel drops completion")
	early = t.turn("what now","room",true,"text",1)
	OS.delay_msec(3)
	check(t.expire().source == "timeout" and t.complete(early.turn,"too late").is_empty(),"timeout + stale reply")
	for i in 40:
		t.turn("unrecorded player text","gate")
	check(t.events().size()==32 and "unrecorded" not in JSON.stringify(t.events()),"bounded private ring")
	check(other.events().size()==1,"isolated actors")
	pack.choices[0].phrases.append("stay")
	check(not other.configure(pack) and other.turn("go","gate").route == "clarify","reject duplicate choices")
	var p := Policy.new()
	check(not p.begin(1,0,100,90,5,false) and not p.begin(1,0,100,NAN,5,true),"travel requires explicit opt-in and clear path")
	var cues := [{"ms":100,"subject":"guest","visible":true,"cue":"need"},{"ms":500,"subject":"guest","visible":true,"cue":"look_back"}]
	check(p.suggest(cues,1000) and not p.suggest(cues,1001),"cooldown")
	cues[1].visible = false
	check(not p.suggest(cues,1010,0),"unseen cue")
	check(p.begin(1,0,100,90,5,true) and p.step(1,449,0,100,true)==0,"windup")
	check(p.step(1,450,0,1000,true)==85 and p.step(1,451,85,1000,true)==0,"frame hitch cannot cross")
	check(not p.resume(2) and p.state=="cancelled","changed path cancels")
	check(p.begin(2,0,100,90,5,true) and p.step(2,500,10,10,false)==0 and p.state=="cancelled","moving obstruction")
	for variant in [false,true]:
		w.restore({"version":1,"inventory":[],"locked":false,"wet":true,"crate":false,"lit":false,"variant":variant})
		h.setup(w)
		await h.ask("递给我一把伞")
		var token: String = w.current.token
		await h.ask("明天早上吃什么")
		check("煎蛋" in h.answer and w.current.token==token and w.current.state=="clarify","preserve context")
		await h.ask("递给我离它近的那一把")
		var near := w._key("red" if variant else "blue")
		check(w.current.target==near and w.current.token==token and h.can_confirm(),"use position instead of color")
		w.body.position.x = 25
		check(not h.can_confirm(),"changed origin invalidates preview")
		w.body.position.x = w.HOME
		w.objects[near].position.x = 158
		check(not h.can_confirm(),"tie after movement")
		w.objects[near].position.x = 303
		w.objects[near].generation += 1
		check(not h.can_confirm(),"respawn invalidates preview")
		w.cancel()
		await h.ask("走到门口")
		var previous: String = w.current.token
		await h.ask("明天早上吃什么")
		check(w.current.token==previous and h.can_confirm() and w.inventory.is_empty(),"no extra authorization")
		for i in 900:
			w.step(1.0/60)
		check(not h.can_confirm() and w.current.reason=="expired","answer cannot extend TTL")
		await h.ask("递给我离它近的那一把")
		check(w.current.get("target")==near,"standalone example")
		await h.ask("不去")
		check(w.current.state=="cancelled","explicit refusal")
	var delivery := Delivery.new()
	w.restore({})
	check(delivery.begin(w),"opt-in")
	for i in 47:
		w.step(1.0/60)
		delivery.advance(1.0/60)
	check(w.body.position.x>w.HOME and w.body.position.x<795,"in motion")
	w.set_crate(true)
	w.step(1.0/60)
	delivery.advance(1.0/60)
	check(not delivery.active() and not delivery.delivered and delivery.receipt.state=="failed","live obstruction")
	var shared := World.Ledger.new()
	shared.reset(1)
	var item := {"id":"bundle","label":"wood","tags":[],"names":[],"verbs":["bring"],"distance":5,"alignment":0,"generation":1}
	var actors := []
	var guard := func(_row): return ""
	for i in 100:
		var actor := "a"+str(i)
		var frame := shared.observe(actor,0,[item])
		shared.propose(actor,frame.token,0,"bring",["bundle"])
		actors.append(shared.confirm(actor,frame.token,0,guard))
	for row in actors:
		shared.settle(row.actor,row.token,1,guard,_give)
		shared.settle(row.actor,row.token,1,guard,_give)
	check(effects==1 and actors.filter(func(x):return x.state=="blocked").size()==99,"100 contenders, one item and replayed receipts")
	h.reader.close()
	var ferry := (load("res://demo/ferry.tscn") as PackedScene).instantiate()
	root.add_child(ferry)
	await process_frame
	for english in [false,true]:
		ferry._language(english)
		for i in 3:
			ferry._select(i)
			await ferry._ask("What’s for breakfast tomorrow?" if english else "明天早上吃什么")
			check(("Millet" if english else "小米粥") in ferry._answer.text,"questions independent of ferry mode")
	ferry.queue_free()
	w.queue_free()
	await process_frame
	print("GAMECUE_COMPANIONS ",JSON.stringify({"checks":checks,"failures":failures,"effects":effects}))
	quit(2 if failures else 0)
