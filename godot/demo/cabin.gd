extends Control
const Planner := preload("res://addons/gamecue_ai/adaptive.gd")
const GroundedPlanner := preload("res://addons/gamecue_ai/grounded.gd")
const SceneTurns := preload("res://addons/gamecue_ai/scene_turns.gd")
const StandardPlanner := preload("res://addons/gamecue_ai/refined.gd")
const ScopedPlanner := preload("res://addons/gamecue_ai/scope.gd")
const ExperimentalPlanner := preload("res://addons/gamecue_ai/turn_guard.gd")
const World := preload("res://demo/cabin_world.gd")
const Art := preload("res://demo/cabin_art.gd")
const Timeline := preload("res://addons/gamecue_ai/motion_timeline.gd")
const INK := Color("173235")
const PAPER := Color("fff2cf")
const HONEY := Color("ffc16c")
var w: World
var art: Art
var timeline := Timeline.new()
var font := SystemFont.new()
var en := false
var labels := {}
var controls := {}
var input: LineEdit
var status_key := ""
var _reader_passed := false
var tween: Tween
var client: Node
var ready_room := false
var previous_threshold := 0.72
const Delivery := preload("res://demo/delivery.gd")
var camp := Delivery.new()
var turns := preload("res://demo/grounded_session.gd").new()
var grounded_turns := false
var scene_turns := false
var _pressed_ticket := ""
var _press_revoked := false
# Editing belongs to the input widget. Closing a menu or clearing dialogue
# must not turn a draft into permission to confirm an older preview.
var _draft := false
var scoped_turns := false
var experimental_turns := false
var menu: MenuButton
var behavior := preload("res://addons/gamecue_ai/behavior_heads.gd").new()
var use_hints := false
var failed_at := -1
var hint_visible := false
var pace := 1.0
var gesture := 1.0
var modulation_token := ""


func say(zh: String, english: String) -> String:
	return english if en else zh


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg in ["--verify-bundle","--check-control","--check-specialists","--inn-closed"] or arg.begins_with("--bridge="):
			get_tree().change_scene_to_file.call_deferred("res://demo/ferry.tscn")
			return
	menu = MenuButton.new()
	behavior.load_profile()
	w = World.new()
	art = Art.new()
	input = LineEdit.new()
	client = get_node("/root/GameCueAI")
	previous_threshold = client.min_similarity
	client.min_similarity = 0.60
	en = OS.get_locale_language() != "zh"
	if "--en" in OS.get_cmdline_user_args() or "--zh" in OS.get_cmdline_user_args():
		en = "--en" in OS.get_cmdline_user_args()
	font.font_names = PackedStringArray(["Microsoft YaHei UI","PingFang SC","Noto Sans CJK SC","Segoe UI","sans-serif"])
	w.en = en
	add_child(w)
	var flags := OS.get_cmdline_user_args()
	_set_policy("--experimental-turns" in flags, "--scoped-turns" in flags,
		"--grounded-turns" in flags, "--scene-turns" in flags)
	turns.setup(w)
	art.w = w
	add_child(art)
	timeline.configure("mei", 1, [{"eventId":"proposal","beats":[{"intentId":"lean","delayMs":0}]}])
	timeline.due.connect(_react)
	menu.position = Vector2(20,6)
	menu.size = Vector2(154,42)
	menu.add_theme_font_override("font",font)
	menu.add_theme_font_size_override("font_size",20)
	menu.add_theme_color_override("font_color",PAPER)
	menu.get_popup().add_theme_font_override("font",font)
	menu.get_popup().id_pressed.connect(_menu)
	menu.about_to_popup.connect(_open_menu)
	add_child(menu)
	_button("camp",182,10,105,35,_camp,false,15)
	_label("mode",297,9,163,35,14,HONEY)
	_button("aside",464,10,112,35,_aside,false,15)
	_button("lookout",584,10,133,35,_lookout)
	_button("ferry",725,10,72,35,_ferry)
	_button("reset",805,10,76,35,_reset)
	_button("language",889,10,83,35,_language)
	for i in 4:
		_button("object"+str(i), [94,239,558,833][i],311,128,30,_point.bind(i),false,14)
	_label("name",32,349,190,31,16,HONEY)
	var info := _label("info",220,350,745,30,14,Color("bccdc3"))
	info.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	var voice := _label("voice",32,379,935,52,21,PAPER)
	voice.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	input.position = Vector2(32,444)
	input.size = Vector2(522,46)
	input.max_length = 160
	input.add_theme_stylebox_override("normal",_style("102226","4e7874"))
	input.add_theme_stylebox_override("focus",_style("102226","f0b35d"))
	input.add_theme_color_override("font_color",PAPER)
	input.add_theme_color_override("font_placeholder_color",Color("b5c5b9"))
	input.add_theme_font_override("font",font)
	input.add_theme_font_size_override("font_size",17)
	input.text_submitted.connect(_ask)
	input.text_changed.connect(_editing)
	add_child(input)
	_button("ask",564,444,112,46,func(): _ask(input.text),true)
	_button("go",686,444,165,46,_confirm,true)
	controls.go.button_down.connect(_arm_confirmation)
	_button("stop",861,444,107,46,_stop)
	for i in 4:
		_button("preset"+str(i),32+i*236,501,227,37,_preset.bind(i),false,16)
	for i in 4:
		_button("setting"+str(i),32+i*236,552,227,33,_toggle.bind(i),false,14)
	ready_room = true
	_refresh()
	if "--check-cabin" in OS.get_cmdline_user_args():
		_test.call_deferred()
	elif "--capture-cabin" in OS.get_cmdline_user_args() and OS.has_feature("editor"):
		if "--capture-camp" in OS.get_cmdline_user_args():
			_camp()
			for i in 175:
				_physics_process(1.0/60)
		elif "--capture-aside" in OS.get_cmdline_user_args():
			_preset(0)
			_aside()
		_capture.call_deferred()


func _draw() -> void:
	draw_rect(Rect2(0,0,1000,600),INK)
	draw_rect(Rect2(0,0,1000,55),Color("15252a"))
	draw_rect(Rect2(0,342,1000,4),Color("b67543"))
	draw_rect(Rect2(0,544,1000,56),Color("142b2e"))


func _style(bg: String, edge: String) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = Color(bg)
	style.set_corner_radius_all(4)
	style.border_color = Color(edge)
	style.set_border_width_all(1)
	style.content_margin_left = 7
	style.content_margin_right = 7
	return style


func _label(id: String, x, y, width, height, size_px, color) -> Label:
	var l := Label.new()
	l.position = Vector2(x,y)
	l.size = Vector2(width,height)
	l.add_theme_font_override("font",font)
	l.add_theme_font_size_override("font_size",size_px)
	l.add_theme_color_override("font_color",color)
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(l)
	labels[id] = l
	return l


func _button(id: String, x, y, width, height, action: Callable, hot := false, px := 16) -> void:
	var b := Button.new()
	b.position = Vector2(x,y)
	b.size = Vector2(width,height)
	b.add_theme_font_override("font",font)
	b.add_theme_font_size_override("font_size",px)
	for field in ["font_color","font_hover_color","font_focus_color","font_pressed_color"]:
		b.add_theme_color_override(field, INK if hot else PAPER)
	b.add_theme_color_override("font_disabled_color",Color("8da19b"))
	b.add_theme_stylebox_override("normal",_style("ffbf68" if hot else "244246","ffd58d" if hot else "537074"))
	b.add_theme_stylebox_override("hover",_style("ffdc8c" if hot else "37605d","e0ab60"))
	b.add_theme_stylebox_override("pressed",_style("dc9e54" if hot else "162626","f7ab52"))
	b.add_theme_stylebox_override("disabled",_style("203638","385655"))
	b.pressed.connect(action)
	controls[id] = b
	add_child(b)


func _ids() -> Array:
	return [w._key("blue" if w.variant else "red"),w._key("red" if w.variant else "blue"),"wood","exit"]


func _refresh() -> void:
	turns.composing = _draft
	menu.text = say("雨夜小屋  ▾","Rain House  ▾")
	if w.current.get("state","") != status_key and w.current.get("reason","") in ["locked","wet","crate"] and use_hints:
		failed_at = Time.get_ticks_msec()
	turns.history.observe(w.current)
	if w.current.get("state")=="delivered":
		turns.history.observe(camp.receipt)
	controls.camp.text = say("试送柴","Carry logs")
	controls.camp.disabled = camp.active()
	labels.mode.text = say("本地   ·   ","Local   ·   ") + (say("模型检索","Model search") if w.model_used else say("物体与感知","Room"))
	controls.language.text = say("English","中文")
	controls.reset.text = say("重置","Reset")
	controls.lookout.text = say("去雨亭","Rain Shelter")
	controls.lookout.tooltip_text = say("试试小梅能看清什么。进入时会取消待办动作，保留小屋进度。",
		"Try Mei’s limited vision. Stops pending actions and keeps the room in memory.")
	controls.ferry.text = say("去渡口","Ferry")
	controls.ask.text = say("发送","Send")
	controls.aside.text = say("明早吃什么？","Breakfast?")
	controls.go.text = say("确认行动","Confirm")
	controls.stop.text = say("停下","Stop")
	labels.name.text = say("小梅   /   同伴","MEI   /   COMPANION")
	input.placeholder_text = say("试试“递给我那把能挡雨的”","Try “Bring me that umbrella”")
	for i in 4:
		var id: String = _ids()[i]
		var b: Button = controls["object"+str(i)]
		b.text = w.objects[id].description if w._seen(id) else say("已交付","Delivered")
		b.disabled = not w._seen(id)
		var hint: bool = id in w.current.get("options",[]) or w.focus == id
		b.add_theme_stylebox_override("normal",_style("86452e" if hint else "302826","ffd695" if hint else "ac7758"))
		controls["preset"+str(i)].text = say(["递给我一把伞","帮我点燃木柴","走到门口","把红伞递给我"][i],["Bring an umbrella","Light the stove","Walk to the door","Bring the red umbrella"][i])
	controls.setting0.text = say("红伞柜   ·   ","Red case   /   ")+ (say("已锁","Locked") if w.locked else say("未锁","Open"))
	controls.setting1.text = say("木柴   ·   ","Wood   /   ")+(say("潮湿","Wet") if w.wet else say("干燥","Dry"))
	controls.setting2.text = say("过道   ·   ","Aisle   /   ")+(say("木箱挡路","Blocked") if w.crate else say("畅通","Clear"))
	controls.setting3.text = say("换一个布局","Swap layout")
	controls.setting1.disabled = w.lit
	var selected: String = w.current.get("target", "")
	var state: String = w.current.get("state","")
	var name_of_item: String = w.objects[selected].description if w._seen(selected) else ""
	controls.go.disabled = not turns.can_confirm()
	controls.stop.disabled = state not in ["preview","running","thinking","clarify"]
	labels.info.text = say("已收到 %d 把伞     /     下方可切换环境状态","Umbrellas received  %d     /     Change the room below") % w.inventory.size()
	var voice := say("外面雨大。要哪把伞？点一下伞，或直接告诉我。","It’s pouring. Point to an umbrella or tell me which one to bring.")
	match state:
		"point":
			voice = say("我看到你指的地方了。要我做什么？","I see where you’re pointing. What do you need?")
		"thinking":
			voice = say("我找找看。","Let me look.")
		"preview":
			voice = say("你指的是「%s」吧？确认后我就过去。","You mean %s? Confirm and I’ll head over.") % name_of_item
		"clarify":
			voice = say("你要哪一个？点一下亮起的物品，我等你确认。","Which one? Pick a highlighted item, then confirm.")
		"running":
			voice = say("我这就过去。","On my way.")
		"succeeded":
			voice = say("伞给你，路上慢点。","Here’s your umbrella. Watch your step.")
			if selected == "wood":
				voice = say("炉子暖起来了。过来烤烤火吧。","The stove is warm now. Come sit by the fire.")
			elif selected == "exit":
				voice = say("我到门口了。","I’m at the door.")
		"blocked","failed","none","cancelled":
			var zh := {"locked":"红伞柜上锁了。等你打开，我再去拿。","wet":"柴还湿着，点不起来。","crate":"木箱把过道挡住了，走不过去。","already":"火已经烧起来啦。","question":"你是在问我吗？我先不动。","stop":"好，我停下。","cancelled":"好，我停下。","expired":"等得有点久了，再说一次吧。","unknown":"没听明白，试试下面的说法。"}
			var english := {"locked":"The red umbrella is locked away. Open its case and ask again.","wet":"The wood is too wet to light.","crate":"There’s a crate in my way. I can’t get through.","already":"The fire is already going.","question":"Was that a question? I’ll wait.","stop":"I’ll stop here.","cancelled":"I’ll stop here.","expired":"That took a while. Please ask again.","unknown":"I’m not sure what you mean. Try an example below."}
			voice = (english if en else zh).get(w.current.reason,say("这里变了，先等一下。","Something changed. Let’s wait."))
	if camp.active():
		controls.stop.disabled = false
		labels.mode.text = say("同伴 · 等待确认","At camp gate") if camp.path.state == "boundary" else say("同伴 · 送柴中","Carrying logs")
		controls.go.disabled = camp.path.state != "boundary" or turns.composing
		labels.info.text = say("营地送柴    /    移动键可随时接管","Camp delivery    /    Move to take over")
		voice = say("门口那位客人冷得直搓手。我给他送捆干柴。","That guest by the door looks cold. I’ll take over some dry wood.")
		if camp.path.state == "boundary":
			voice = say("再往前就要进营地了。要我把柴送过去吗？","The camp starts at this line. Shall I cross and deliver the wood?")
	elif state == "delivered":
		voice = say("柴已经送到。今晚他能睡个暖和觉了。","He’s got the wood. At least he’ll be warm tonight.")
	if state == "clarify" and w.current.get("verb") == "bring":
		labels.info.text = say("你在左窗边   /   说离谁近，或直接点伞","You’re by the left window   /   Say who it’s closest to")
		controls.preset0.text = say("离你最近的","Closest to you")
		controls.preset3.text = say("拿把伸手就够得着的","Easiest to reach") if client.bundle_status.tier == "generate" else say("离我最近的","Closest to me")
		input.placeholder_text = say("试试“离你最近的”或“离我最近的”","Try “closest to you” or “closest to me”")
	if turns.source in ["spatial","review"] and state == "preview":
		var origin := say("我","me") if turns._relation.begins_with("actor.") else say("你","you")
		var distance := say("最远","farthest from") if turns._relation.ends_with(".far") else say("最近","closest to")
		voice = say("离%s%s的是%s。要我拿来吗？","The one %s %s is the %s. Shall I bring it?") % ([distance,origin,name_of_item] if en else [origin,distance,name_of_item])
	if turns.answer != "":
		voice = turns.answer
		if state == "preview":
			labels.info.text = say("待确认   /   %s     ·     确认或停下","Still pending   /   %s     ·     Confirm or stop") % name_of_item
		elif state == "clarify":
			labels.info.text = say("还在等你选伞   /   你在左窗边，或直接点一下伞","You’re by the left window   /   Choose an umbrella")
	if turns.source != "":
		labels.mode.text = {"spatial":say("现场距离","Live distance"), "review":say("模型复核 + 距离","Model + distance"),"clarify":say("请说具体些","Clarify"),"pending":say("本地判断中","Checking"),"model":say("闲聊 · 本地检索","Aside · search")}.get(turns.source,say("闲聊 · 本地","Aside · local"))
	if turns.source in ["memory","reference","none","cancel"]:
		labels.mode.text = say("回忆","Memory") if turns.source=="memory" else say("现场 · 本地","Room · local")
	if hint_visible:
		voice = {"wet":say("要不要先晾干这捆柴？","Shall we dry those logs first?"),"locked":say("要不要看看另一把伞？","Want to try the other umbrella?"),"crate":say("要不要先把木箱搬开？","Shall we move the crate first?")}.get(w.current.get("reason",""),voice)
	labels.voice.text = voice
	status_key = state


func _physics_process(delta: float) -> void:
	if not ready_room:
		return
	if w.current.is_empty() and not turns.composing:
		turns.prewarm(client)
	w.step(delta * (pace if w.current.get("state")=="running" and w.current.get("token")==modulation_token else 1.0))
	if hint_visible and not behavior.pending(Time.get_ticks_msec()):
		hint_visible = false
		_refresh()
	turns.history.clock += 1
	var prior := camp.path.state
	camp.advance(delta)
	var changed := turns.poll() or prior != camp.path.state
	if w.current.get("state","") != status_key:
		if w.current.get("state") in ["expired","cancelled","failed","succeeded","blocked"]:
			turns.clear()
		_refresh()
	elif changed:
		_refresh()
	timeline.tick(Time.get_ticks_msec())


func _react(_cue: Dictionary) -> void:
	if tween:
		tween.kill()
	tween = create_tween()
	tween.tween_property(art,"accent",gesture if modulation_token!="" and w.current.get("token")==modulation_token else 1.0,0.14).set_trans(Tween.TRANS_SINE)
	tween.tween_property(art,"accent",0.0,0.28).set_trans(Tween.TRANS_SINE)


func _dismiss_hint() -> void:
	behavior.cancel()
	failed_at = -1
	hint_visible = false


func _look_back(now: int) -> void:
	if not use_hints or failed_at < 0 or now - failed_at > 3000 or camp.active():
		return
	if w.current.get("reason","") not in ["locked","wet","crate"]:
		return
	var events := [{"ms":failed_at,"subject":"guest","visible":true,"cue":"need"},
		{"ms":now,"subject":"guest","visible":true,"cue":"look_back"}]
	if behavior.suggest(events,now):
		hint_visible = true
		_refresh()


func _editing(_text: String) -> void:
	_dismiss_hint()
	_draft = true
	_pressed_ticket = ""
	_press_revoked = true
	if scene_turns or (grounded_turns and not _text.strip_edges().is_empty()):
		await turns.interrupt()
		if camp.active():
			camp.cancel()
	else:
		turns.clear()
	if w.current.get("state") == "thinking":
		w.cancel()
	if camp.active() and camp.path.state != "boundary":
		camp.cancel()
	_refresh()


func _set_policy(enabled: bool, scoped := false, grounded := false, scene := false) -> void:
	# Keep room history, inventory and model loading independent of policy.
	# Never transfer a pending command or an accepted vote across a switch.
	if ready_room:
		_stop()
	if not _pressed_ticket.is_empty():
		_press_revoked = true
	_pressed_ticket = ""
	scene_turns = scene
	grounded_turns = grounded and not scene
	scoped_turns = scoped and not (grounded or scene)
	experimental_turns = enabled and not (scoped or grounded or scene)
	turns.invalidate_reviews()
	var current: Planner = StandardPlanner.new()
	if scene_turns:
		current = SceneTurns.new()
	elif grounded_turns:
		current = GroundedPlanner.new()
	elif scoped_turns:
		current = ScopedPlanner.new()
	elif experimental_turns:
		current = ExperimentalPlanner.new()
	if current is StandardPlanner:
		current.load_profile()
	turns.planner = current


func _open_menu() -> void:
	if camp.active() or w.current.get("state") in ["running","thinking"]:
		_stop()
	var popup := menu.get_popup()
	popup.clear()
	popup.add_item(say("回忆最近的事","Recall last event"),0)
	popup.add_item(say("保存小屋    F6","Save room    F6"),1)
	popup.add_item(say("读取小屋    F9","Load room    F9"),2)
	popup.add_item(say("导出本句和场景    F8","Export input + scene    F8"),5)
	popup.set_item_disabled(popup.get_item_index(5),turns.trace.is_empty() or turns.review!="")
	popup.add_check_item(say("点击小梅获取提示","Tap Mei for hints"),4)
	popup.set_item_checked(popup.get_item_index(4),use_hints)
	popup.add_check_item(say("实验性语句理解","Experimental phrasing"),6)
	popup.set_item_checked(popup.get_item_index(6),experimental_turns)
	popup.add_check_item(say("分句判断 · 测试","Clause scope · beta"),7)
	popup.set_item_checked(popup.get_item_index(7),scoped_turns)
	popup.add_check_item(say("意图与现场 · 测试","Grounded turns · beta"),8)
	popup.set_item_checked(popup.get_item_index(8),grounded_turns)
	popup.add_check_item(say("场景理解 · 测试","Scene turns · beta"),9)
	popup.set_item_checked(popup.get_item_index(9),scene_turns)
	popup.set_item_tooltip(popup.get_item_index(9),say("试试用位置指物或中途改口。每次改口后都要重新确认。",
		"Try directions and corrections using visible objects. Confirm each new choice."))
	popup.add_separator()
	popup.add_item(say("百人避雨","Crowd in the rain"),3)


func _turn_record() -> Dictionary:
	var record: Dictionary = turns.trace.duplicate(true)
	if scene_turns:
		record.policy = "scene"
	elif grounded_turns:
		record.policy = "grounded"
	else:
		record.policy = "scoped" if scoped_turns else ("responsive" if experimental_turns else "refined")
	return record


func _export_turn() -> void:
	# Local only, on explicit request. Never write over a previous turn.
	if turns.trace.get("context",{}).is_empty() or turns.review!="":
		return
	var path := "user://gamecue-%d-%d.local.json"%[int(Time.get_unix_time_from_system()),Time.get_ticks_usec()]
	if FileAccess.file_exists(path):
		return
	var file := FileAccess.open(path,FileAccess.WRITE)
	var saved := false
	if file:
		file.store_string(JSON.stringify(_turn_record(),"",true,true))
		file.flush()
		saved = file.get_error()==OK
		file.close()
	turns.answer = say("已保存本句和场景到 ","Saved input + scene to ")+path if saved else say("导出失败。","Export failed.")
	_refresh()


func _menu(id: int) -> void:
	if id==5:
		_export_turn()
		return
	_dismiss_hint()
	if camp.active() or w.current.get("state") in ["running","thinking"]:
		_stop()
	turns.clear()
	match id:
		6, 7, 8, 9:
			_set_policy(id == 6 and not experimental_turns, id == 7 and not scoped_turns,
				id == 8 and not grounded_turns, id == 9 and not scene_turns)
			turns.answer = say("已切换到实验模式。请重新说一遍，行动前仍要确认。","Experimental phrasing on. Ask again and confirm before I act.") if experimental_turns else say("已切回标准模式。请重新说一遍。","Standard phrasing on. Please ask again.")
			if scene_turns:
				turns.answer = say("已切到场景理解。改口会停下旧动作，选好后请重新确认。",
					"Scene turns on. Editing stops the previous action. Confirm your new choice before I act.")
			elif grounded_turns:
				turns.answer = say("已切到意图与现场。输入新指令会停止旧动作，改口后需重新确认。",
					"Grounded turns on. New input stops the old action. Confirm the new choice before I act.")
			elif scoped_turns:
				turns.answer = say("已切到分句判断。请重新说一遍，行动前仍要确认。","Clause scope on. Ask again and confirm before I act.")
			turns.source = "none"
			_refresh()
			return
		0: turns.answer = turns.history.recall(en)
		4:
			use_hints = not use_hints
			turns.answer = say("行动受阻后，三秒内点我试试。","Tap me within three seconds of a blocked action.") if use_hints else say("好，我会安静些。","I’ll keep quiet.")
		1:
			var saved := turns.history.save_room(w,camp.delivered and camp._epoch==w.epoch)
			turns.answer = say("已保存小屋和小梅的亲历记录。","Saved the room and Mei’s memories.") if saved else say("没有保存成功。","Save failed.")
		2:
			if turns.history.load_room(w,camp):
				input.text = ""
				_draft = false
				turns.answer = say("已读档。","Restored. ") + turns.history.recall(en)
			else:
				turns.answer = say("没有可用的存档。","No valid save yet.")
		3:
			_stop()
			get_tree().change_scene_to_file("res://demo/crowd.tscn")
			return
	turns.source = "memory"
	_refresh()


func _camp() -> void:
	_dismiss_hint()
	turns.clear()
	input.text = ""
	_draft = false
	if camp.begin(w):
		timeline.trigger("proposal",[],1,Time.get_ticks_msec())
	else:
		turns.answer = say("先确认过道畅通。重置小屋可以重新试送。","Check the aisle. Reset the room to try the delivery again.")
	_refresh()


func _aside() -> void:
	_ask(say("明天早上吃什么？","What’s for breakfast tomorrow?"))


func _ask(text: String) -> void:
	if text.strip_edges().is_empty():
		return
	_dismiss_hint()
	_draft = false
	_pressed_ticket = ""
	input.text = text
	var before := w.current.get("state","") as String
	if camp.active() and (grounded_turns or scene_turns):
		camp.cancel()
	if camp.active():
		if turns.talk.is_stop(text) or text.strip_edges().to_lower() in ["不去","no","stay","不要","算了"]:
			_stop()
			return
		turns.clear()
		await turns._aside(text,client,camp.path.state == "boundary")
	else:
		await turns.ask(text,client)
	if not is_inside_tree():
		return
	if w.current.get("state") == "preview" and w.current.get("token") != modulation_token:
		var axes := behavior.modulate(text)
		pace = clampf(0.8+0.4*axes.urgency,0.8,1.2)
		gesture = clampf(0.75+0.5*axes.intensity,0.75,1.25)
		modulation_token = w.current.token
	if w.current.get("state") == "preview" and before != "preview":
		timeline.trigger("proposal",[],1,Time.get_ticks_msec())
	_refresh()


func _preset(i: int) -> void:
	_ask(controls["preset"+str(i)].text)


func _arm_confirmation() -> void:
	_press_revoked = false
	_pressed_ticket = ""
	if _draft:
		return
	if camp.active() and camp.path.state == "boundary":
		_pressed_ticket = camp.receipt.get("token","")
	elif turns.can_confirm():
		_pressed_ticket = w.current.token


func _confirm() -> void:
	# Releasing a press begun under another policy must not act on the new preview.
	if _press_revoked or _draft:
		return
	var receipt := _pressed_ticket
	_pressed_ticket = ""
	if camp.active():
		if receipt.is_empty() or receipt != camp.receipt.get("token"):
			return
		if not turns.composing and camp.path.resume(w.epoch):
			turns.clear()
			_refresh()
		return
	if not turns.can_confirm_token(receipt):
		return
	turns.clear()
	w.confirm()
	_refresh()


func _stop() -> void:
	_dismiss_hint()
	camp.cancel()
	turns.clear()
	w.cancel()
	_refresh()


func _reset() -> void:
	_dismiss_hint()
	behavior.reset()
	modulation_token = ""
	camp.cancel()
	camp = Delivery.new()
	w.restore({})
	turns.setup(w)
	input.text = ""
	_draft = false
	_refresh()


func _toggle(i: int) -> void:
	_dismiss_hint()
	camp.cancel()
	turns.clear()
	match i:
		0: w.locked = not w.locked
		1: w.wet = not w.wet
		2: w.set_crate(not w.crate)
		3:
			var save := w.save_state()
			save.variant = not w.variant
			save.inventory = []
			w.restore(save)
			camp = Delivery.new()
			turns.setup(w)
	_refresh()


func _language() -> void:
	_dismiss_hint()
	camp.cancel()
	en = not en
	w.en = en
	var delivered_here := camp._epoch == w.epoch and camp.delivered
	w.restore(w.save_state())
	# A language switch recreates the world clock. Keep the fact, never the
	# previous timeline, cooldown, outstanding receipt or a past room’s state.
	camp = Delivery.new()
	camp.delivered = delivered_here
	turns.clear()
	turns.talk.configure(turns._pack,int(en))
	camp._epoch = w.epoch
	input.text = ""
	_draft = false
	_refresh()


func _exit_tree() -> void:
	turns.close()
	if is_instance_valid(client):
		client.cancel_current()
		client.min_similarity = previous_threshold


func _lookout() -> void:
	if not is_visible_in_tree():
		return
	var shelter := preload("res://demo/lookout.tscn").instantiate()
	# Keep the room, its draft and its history in memory. No save-file round trip
	# and no pending command or held confirmation across the scene boundary.
	_pressed_ticket = ""
	_press_revoked = true
	_stop()
	client.cancel_current()
	input.release_focus()
	var prior := process_mode
	hide()
	process_mode = Node.PROCESS_MODE_DISABLED
	var layer := CanvasLayer.new()
	layer.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(layer)
	shelter.en = en
	shelter.return_requested.connect(layer.queue_free, CONNECT_ONE_SHOT)
	layer.tree_exited.connect(func():
		if is_inside_tree() and not is_queued_for_deletion():
			process_mode = prior
			show()
			controls.lookout.grab_focus()
	, CONNECT_ONE_SHOT)
	layer.add_child(shelter)


func _ferry() -> void:
	camp.cancel()
	turns.clear()
	w.cancel()
	get_tree().change_scene_to_file("res://demo/ferry.tscn")


func _point(i: int) -> void:
	_dismiss_hint()
	camp.cancel()
	turns.clear()
	var id: String = _ids()[i]
	if not w._seen(id):
		return
	if w.current.get("state") == "clarify" and id in w.current.options:
		_draft = false
		_pressed_ticket = ""
		input.text = ""
		w.choose(id)
	else:
		w.cancel()
		w.focus = "" if w.focus == id else id
		w.current = {"state":"point"} if w.focus != "" else {}
	_refresh()


func _input(event: InputEvent) -> void:
	if not ready_room:
		return
	if camp.active():
		var key_move: bool = event is InputEventKey and event.pressed and (event.keycode in [KEY_UP,KEY_LEFT,KEY_DOWN,KEY_RIGHT] or (not input.has_focus() and event.keycode in [KEY_A,KEY_W,KEY_S,KEY_D]))
		var stick: bool = event is InputEventJoypadMotion and event.axis in [JOY_AXIS_LEFT_X,JOY_AXIS_LEFT_Y] and absf(event.axis_value)>0.2
		if key_move or stick or event.is_action_pressed("ui_left") or event.is_action_pressed("ui_right"):
			_stop()
	if event is InputEventKey and event.pressed and not event.echo and event.keycode in [KEY_F6,KEY_F8,KEY_F9]:
		_menu(5 if event.keycode==KEY_F8 else (1 if event.keycode==KEY_F6 else 2))
		return
	if event.is_action_pressed("ui_cancel"):
		_stop()
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT and event.position.y > 96 and event.position.y < 310:
		if absf(event.position.x - w.body.position.x) < 39:
			_look_back(Time.get_ticks_msec())
			return
		for i in 4:
			if absf(event.position.x - w.objects[_ids()[i]].position.x) < 52:
				_point(i)
				break


func _capture() -> void:
	await get_tree().create_timer(0.4).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("user://cabin.png")
	get_tree().quit()


func _check_grounded() -> void:
	var ok := true
	var stops := 0
	var replaced := 0
	var completed := 0
	for english in [false,true]:
		if en != english:
			_language()
		_reset()
		await _ask(say("帮我拿把雨伞","Bring an umbrella"))
		await _ask(say("拿你手边的那把","The one by your feet"))
		ok = ok and turns.can_confirm() and w.current.get("target")=="cabin.blue"
		controls.go.button_down.emit()
		await _ask(say("改成红的吧","Make that red instead"))
		controls.go.pressed.emit()
		if w.current.get("state")=="preview" and w.current.get("target")=="cabin.red" and not w.moving:
			replaced += 1
		controls.go.button_down.emit()
		controls.go.pressed.emit()
		for i in 10:
			w.step(1.0/60)
		ok = ok and w.current.get("state")=="running"
		await _ask(say("我刚才说“拿红伞”，现在取消。","I said bring the red umbrella, but cancel now."))
		var where := w.body.position
		for i in 240:
			w.step(1.0/60)
		if turns.trace.get("decision")=="cancel" and w.body.position==where and w.inventory.is_empty():
			stops += 1
		_reset()
		await _ask(say("把红伞递给我","Bring the red umbrella"))
		controls.go.button_down.emit()
		controls.go.pressed.emit()
		for i in 240:
			w.step(1.0/60)
		if w.inventory==["cabin.red"] and w.current.get("state")=="succeeded":
			completed += 1
	ok = ok and replaced==2 and stops==2 and completed==2
	print("GAMECUE_SCENE " if scene_turns else "GAMECUE_GROUNDED ",JSON.stringify({"ok":ok,"languages":2,"old_click_blocked":replaced,
		"running_cancelled":stops,"confirmed":completed,"tier":client.bundle_status.tier}))
	get_tree().quit(0 if ok else 2)


func _test() -> void:
	var ok := true
	var probes := []
	var deadline := Time.get_ticks_msec() + 30000
	while client.bundle_status.state == "warming" and Time.get_ticks_msec() < deadline:
		await get_tree().process_frame
	if "--with-encoder" in OS.get_cmdline_user_args():
		ok = client.bundle_status.state == "ready"
		turns.prewarm(client)
		while turns.warming and Time.get_ticks_msec() < deadline:
			await get_tree().physics_frame
	if grounded_turns or scene_turns:
		await _check_grounded()
		return
	for english in [false,true]:
		if en != english:
			_language()
		_reset()
		if "--with-encoder" in OS.get_cmdline_user_args():
			var begin := Time.get_ticks_usec()
			await _ask(say("给我拿件雨具","Hand me some rainwear"))
			probes.append([w.model_used, w.current.get("state"), Time.get_ticks_usec()-begin])
			ok = ok and w.model_used and w.current.state == "clarify" and w.current.options.size() == 2
			_stop()
			_reset()
		controls.preset3.pressed.emit()
		var previous: String = w.current.token
		input.text_changed.emit("new request")
		ok = ok and controls.go.disabled and w.current.state == "preview"
		controls.aside.pressed.emit()
		ok = ok and w.current.token == previous and turns.talk.events().back().fact == "breakfast" and not controls.go.disabled
		controls.stop.pressed.emit()
		ok = ok and controls.go.disabled and w.current.state == "cancelled"
		controls.preset0.pressed.emit()
		controls.aside.pressed.emit()
		controls.preset0.pressed.emit()
		ok = ok and w.current.get("target") == "cabin.blue" and w.current.state == "preview" and w.inventory.is_empty()
		controls.stop.pressed.emit()
		controls.preset0.pressed.emit()
		ok = ok and w.current.state == "clarify"
		controls.object0.pressed.emit()
		ok = ok and w.current.state == "preview"
		controls.setting0.pressed.emit()
		controls.go.button_down.emit()
		controls.go.pressed.emit()
		ok = ok and w.current.reason == "locked"
		controls.setting0.pressed.emit()
		controls.preset3.pressed.emit()
		controls.go.button_down.emit()
		controls.go.pressed.emit()
		for i in 210:
			w.step(1.0/60)
		ok = ok and w.current.state == "succeeded" and w.inventory == ["cabin.red"]
		controls.preset1.pressed.emit()
		controls.go.button_down.emit()
		controls.go.pressed.emit()
		ok = ok and w.current.reason == "wet"
		_menu(4)
		controls.preset1.pressed.emit()
		controls.go.button_down.emit()
		controls.go.pressed.emit()
		if failed_at < 0:
			ok = false
		_look_back(failed_at+500)
		ok = ok and hint_visible and not w.lit and not w.moving
		_menu(4)
		ok = ok and not hint_visible and not use_hints
		controls.preset2.pressed.emit()
		controls.go.button_down.emit()
		controls.go.pressed.emit()
		controls.stop.pressed.emit()
		ok = ok and w.current.state == "cancelled"
		controls.setting3.pressed.emit()
		controls.preset3.pressed.emit()
		ok = ok and w.current.target == "loft.red"
		_reset()
		controls.camp.pressed.emit()
		for i in 210:
			_physics_process(1.0/60)
		ok = ok and camp.path.state == "boundary" and w.body.position.x == 795.0 and not camp.delivered
		controls.aside.pressed.emit()
		ok = ok and camp.path.state == "boundary" and not controls.go.disabled and turns.source == "authored"
		controls.go.button_down.emit()
		controls.go.pressed.emit()
		for i in 70:
			_physics_process(1.0/60)
		ok = ok and camp.delivered and camp.receipt.get("state") == "succeeded"
		_reset()
		_camp()
		var key := InputEventKey.new()
		key.keycode = KEY_LEFT
		key.pressed = true
		_input(key)
		ok = ok and not camp.active() and w.body.position.x == w.HOME
	if "--with-reader" in OS.get_cmdline_user_args():
		_reset()
		await _ask("递给我一把伞")
		await _ask("拿把伸手就够得着的")
		var until := Time.get_ticks_msec() + 3000
		while turns.review != "" and Time.get_ticks_msec() < until:
			await get_tree().physics_frame
		_reader_passed = turns.source == "review" and w.current.get("target") == "cabin.blue"
		ok = ok and _reader_passed
		print("GAMECUE_REVIEW ",_reader_passed)
	print("GAMECUE_HOUSE ", JSON.stringify({"ok":ok,"languages":2,"model":probes}))
	get_tree().quit(0 if ok else 2)
