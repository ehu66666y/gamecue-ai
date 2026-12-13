extends RefCounted
const Journal := preload("res://addons/gamecue_ai/actor_journal.gd")
const World := preload("res://demo/cabin_world.gd")
const FILE := "user://gamecue-rain-house-v1.json"
const LINES := {
	"locked":["上次试过，红伞柜那时锁着。","The red case was locked when I tried it."],
	"wet":["上回生火时，木柴还是湿的。","The wood was wet when I tried to light it."],
	"crate":["上次走到一半，过道被木箱挡住了。","A crate blocked the aisle last time."],
	"exit":["我记得那次走到了门口。","I made it to the door that time."],
	"wood":["那次炉火点着了。","I got the stove lit that time."],
	"red":["我上次递给你的是红伞。","I handed you the red umbrella then."],
	"blue":["那次我递给你一把蓝伞。","I handed you the blue umbrella then."],
	"camp":["我把那捆干柴送到了营地。","I delivered that bundle of wood to camp."]}
var journal := Journal.new()
var clock := 0
var count := 0
var _token := ""
var _scope := ""


func reset(variant: bool) -> void:
	_scope = "loft" if variant else "cabin"
	journal.configure("mei",_scope,LINES.keys(),32)
	count = 0
	clock = 0
	_token = ""


func observe(row: Dictionary) -> void:
	if row.get("state") not in ["blocked","failed","succeeded"] or not row.has("token") or row.token == _token:
		return
	_token = row.token
	var id: String = row.get("reason","")
	if row.state == "succeeded":
		id = str(row.get("target","")).get_slice(".",1) if "." in str(row.get("target","")) else row.target
		if row.target == "camp.bundle":
			id = "camp"
	if id in LINES and journal.witness(count+1,clock,id,true):
		count += 1


func permitted() -> Array:
	return LINES.keys()


func recall(english: bool, fact := "") -> String:
	var items := journal.recent(clock,permitted() if fact=="" else [fact])
	if items.is_empty():
		return "I don’t remember that happening." if english else "这件事我还没亲身经历过。"
	return LINES[items[0].fact][int(english)]


func save_room(w: World, delivered: bool, path := FILE) -> bool:
	if not path.begins_with("user://") or ".." in path or _scope!=("loft" if w.variant else "cabin"):
		return false
	var payload := JSON.stringify({"schema":1,"room":w.save_state(),"history":journal.snapshot(),"clock":clock,"delivered":delivered})
	var file := FileAccess.open(path+".part",FileAccess.WRITE)
	if not file:
		return false
	file.store_line(payload.sha256_text())
	file.store_string(payload)
	file.flush()
	var ok := file.get_error()==OK
	file.close()
	return ok and DirAccess.rename_absolute(ProjectSettings.globalize_path(path+".part"), ProjectSettings.globalize_path(path)) == OK


func load_room(w: World, camp: RefCounted, path := FILE) -> bool:
	if not path.begins_with("user://") or ".." in path or not FileAccess.file_exists(path):
		return false
	var file := FileAccess.open(path,FileAccess.READ)
	if not file or file.get_length()>32768:
		return false
	var checksum := file.get_line()
	var payload := file.get_buffer(file.get_length()-file.get_position()).get_string_from_utf8()
	file.close()
	if payload.sha256_text()!=checksum:
		return false
	var data: Variant = JSON.parse_string(payload)
	if not data is Dictionary or data.size()!=5 or data.get("schema")!=1 or not data.get("delivered") is bool or not Journal._integer(data.get("clock")):
		return false
	if not data.get("room") is Dictionary or not data.room.get("variant") is bool or not data.get("history") is Dictionary:
		return false
	var scope := "loft" if data.room.variant else "cabin"
	var fresh := Journal.new()
	fresh.configure("mei",scope,LINES.keys(),32)
	if not fresh.restore(data.history,int(data.clock)) or not w.restore(data.room):
		return false
	# restore() invalidated the previous epoch. Never replay a pending move.
	camp.cancel()
	camp._epoch = w.epoch
	camp.delivered = data.delivered
	camp.receipt = {}
	camp.path = camp.Approach.new()
	w.current = {}
	journal = fresh
	_scope = scope
	clock = int(data.clock)
	var rows: Array = data.history.events
	count = 0 if rows.is_empty() else int(rows.back().seq)
	_token = ""
	return true
