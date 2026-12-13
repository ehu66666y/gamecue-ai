extends SceneTree
const World := preload("res://demo/cabin_world.gd")
const Host := preload("res://demo/companion_session.gd")
const Delivery := preload("res://demo/delivery.gd")
const Journal := preload("res://addons/gamecue_ai/actor_journal.gd")
var n := 0
var failures := 0
var granted := ["rain"]



func _initialize() -> void:
	run.call_deferred()


func check(ok: bool, label: String) -> void:
	n += 1
	if not ok:
		failures += 1
		printerr("FAIL: ",label)


func run() -> void:
	var j := Journal.new()
	check(j.configure("mei","camp",["rain","hidden"],16),"init")
	check(not j.witness(1,1,"rain",false),"invisible")
	for i in 20:
		check(j.witness(i+1,i,"rain" if i%2==0 else "hidden",true),"append")
	check(not j.witness(20,20,"rain",true),"duplicate sequence")
	check(j.recent(20,["rain","hidden"]).size()==16,"bounded")
	check(j.recent(20,["rain"],3).size()==1 and j.recent(20,[],2).is_empty(),"scope and age")
	var doc: Dictionary = JSON.parse_string(JSON.stringify(j.snapshot()))
	check(j.restore(doc,20),"restore JSON")
	doc.events[0].fact="secret"
	check(not j.restore(doc,20) and j.recent(20,["rain"]).size()==8,"invalid event atomic")
	doc=j.snapshot()
	doc.actor="lin"
	check(not j.restore(doc,20),"actor isolation")
	doc=j.snapshot()
	doc.world="other"
	check(not j.restore(doc,20),"world isolation")
	var ui := Node.new()
	root.add_child(ui)
	ui.set_script(preload("res://tests/memory_provider.gd"))
	var can_show := func():return granted
	var labels := {"rain":"it rained","hidden":"secret"}
	check((await j.search("rain",20,10,can_show,labels,ui)).seq==19 and ui.get("ids")==["rain"],"rank only allowed observations")
	ui.set("revoke",func():granted=[])
	check((await j.search("revoke",20,10,can_show,labels,ui)).is_empty(),"access revoked")
	ui.queue_free()
	var w := World.new()
	root.add_child(w)
	await physics_frame
	var h := Host.new()
	h.setup(w)
	var camp := Delivery.new()
	await h.ask("帮我点燃木柴")
	var result := w.confirm()
	h.history.observe(result)
	h.history.observe(result)
	check(h.history.count==1 and "湿" in h.history.recall(false),"one witnessed failure")
	var path := "user://session-test-"+str(Time.get_ticks_usec())+".json"
	check(h.history.save_room(w,false,path) and h.history.save_room(w,false,path),"save, overwrite")
	w.wet=false
	await h.ask("走到门口")
	var old: String = w.current.token
	check(h.history.load_room(w,camp,path) and w.wet and w.current.is_empty(),"load content")
	check(w.book.confirm(w.DEMO,old,w.tick,w.guard).is_empty(),"discard preview on load")
	await h.ask("你还记得上次发生的事吗")
	check(h.source=="memory" and "湿" in h.answer,"recall past")
	var f := FileAccess.open(path,FileAccess.WRITE)
	f.store_string("invalid")
	f.close()
	check(not h.history.load_room(w,camp,path) and w.wet,"ignore corruption")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
	for row in [["走到门口","exit"],["请把炉子点燃","wood"],["递给我离它近的那一把","cabin.blue"],["左边的","cabin.red"],["red one please","cabin.red"],["pass the blue one to me","cabin.blue"]]:
		await w.ask("Bring an umbrella")
		await h.ask(row[0])
		check(w.current.get("target")==row[1] and not w.moving,"reference "+row[0])
	for phrase in ["我打算去门口透透气","I plan to get the red umbrella","伞是什么颜色","有人说过要生火吗","今天天气怎么样","Can you sing?","the blue sky","hand it to me","我有辆红车"]:
		await w.ask("Bring an umbrella")
		await h.ask(phrase)
		check(w.current.get("state")=="clarify","no proposal "+phrase)
	h.close()
	w.queue_free()
	await process_frame
	print("GAMECUE_SESSION ",n," failures=",failures)
	quit(2 if failures else 0)
