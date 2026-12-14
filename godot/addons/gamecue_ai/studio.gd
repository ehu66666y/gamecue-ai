@tool
extends VBoxContainer
## Editor-only intent inspector. It never connects to a game autoload or grants a receipt.
const Planner := preload("res://addons/gamecue_ai/adaptive.gd")
const Grounded := preload("res://addons/gamecue_ai/grounded.gd")
const SceneTurns := preload("res://addons/gamecue_ai/scene_turns.gd")
const Adaptive := preload("res://addons/gamecue_ai/refined.gd")
const Scoped := preload("res://addons/gamecue_ai/scope.gd")
const Experimental := preload("res://addons/gamecue_ai/turn_guard.gd")
const LIMIT := 65536
const EXAMPLES := ["Red, wait, switch to blue", "红的好了，啊等等，换成蓝的"]
const ROUTES := ["propose", "cancel", "clarify", "aside", "ignore", "review", "defer"]
const LAB := {
	"actor": "mei", "revision": 1, "choosing": true,
	"targets": [
		{"id": "red", "aliases": ["红", "red"], "actor_distance": 2.0, "player_distance": 6.0},
		{"id": "blue", "aliases": ["蓝", "blue"], "actor_distance": 6.0, "player_distance": 2.0}
	]
}
const OUTPUT := "user://gamecue_studio"

## Rows show measured stage cost, in original order. Gaps and unmeasured routing
## time are deliberately not attributed to another stage.
class StageBars extends Control:
	signal picked(event: Dictionary)
	var rows := []
	var focus := []
	var chosen := Color.WHITE
	var hits := []

	func _draw() -> void:
		hits.clear()
		var longest := 1
		for row in rows:
			var total := 0
			for stage in row:
				total += int(stage.us)
			longest = maxi(longest, total)
		var h := size.y / maxi(1, rows.size())
		for i in rows.size():
			var x := 0.0
			draw_rect(Rect2(0, i * h, size.x, h - 2), Color(chosen, 0.08))
			for j in rows[i].size():
				var stage: Dictionary = rows[i][j]
				var width := size.x * int(stage.us) / longest
				var bounds := Rect2(x, h * i, width, h - 2)
				x += width
				if width > 0:
					var active := not focus.is_empty() and is_same(stage, focus[i])
					draw_rect(bounds, Color(chosen, 1.0 if active else 0.28 + 0.20 * (j % 2)))
					hits.append([bounds, stage])

	func _gui_input(event: InputEvent) -> void:
		if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
			for hit in hits:
				if hit[0].has_point(event.position):
					picked.emit(hit[1])
					accept_event()
					break


var runtime: Planner = Adaptive.new()
var original := {}
var comparison := {}
var imported := false
var imported_context := {}
var keep_scene := CheckBox.new()
var zh := OS.get_locale_language() == "zh"
var prompt := LineEdit.new()
var budget := SpinBox.new()
var cache := CheckBox.new()
var experts := CheckBox.new()
var experimental := CheckBox.new()
var scoped := CheckBox.new()
var grounded := CheckBox.new()
var scene_turns := CheckBox.new()
var reuse_votes := CheckBox.new()
var floor_score := SpinBox.new()
var vote_bar: Container
var stages := Tree.new()
var bars := StageBars.new()
var details := RichTextLabel.new()
var summary := Label.new()
var status := Label.new()
var open_file := FileDialog.new()
var draft := ConfirmationDialog.new()
var expected := OptionButton.new()
var target := OptionButton.new()
var _labels := {}
var _lines: Array = []
var _selected := 0
var _scale := 1.0


func _t(en: String, cn: String) -> String:
	return cn if zh else en


func _row(flow := false) -> Container:
	var line: Container = HFlowContainer.new() if flow else HBoxContainer.new()
	line.add_theme_constant_override("h_separation" if flow else "separation", roundi(6 * _scale))
	add_child(line)
	return line


func _label(parent: Control, node: Control, en: String, cn: String) -> void:
	parent.add_child(node)
	_labels[node] = [en, cn]


func _button(parent: Control, key: String, en: String, cn: String, action: Callable) -> void:
	var btn := Button.new()
	btn.name = key
	btn.pressed.connect(action)
	_label(parent, btn, en, cn)


func _ready() -> void:
	(runtime as Adaptive).load_profile()
	_scale = maxf(1.0, get_theme_default_font_size() / 15.0)
	add_theme_constant_override("separation", roundi(6 * _scale))
	var line := _row()
	prompt.name = "Prompt"
	prompt.clear_button_enabled = true
	prompt.size_flags_horizontal = SIZE_EXPAND_FILL
	prompt.text = EXAMPLES[int(zh)]
	prompt.text_submitted.connect(func(_value: String): inspect())
	prompt.text_changed.connect(_prompt_changed)
	line.add_child(prompt)
	keep_scene.visible = false
	_label(line, keep_scene, "Use imported scene", "沿用导入场景")
	_button(line, "Inspect", "Inspect", "分析", inspect)
	_button(line, "Replay", "Replay", "重放", replay)
	_button(line, "Locale", "中文", "EN", _locale)

	var settings := _row(true)
	_label(settings, Label.new(), "Budget µs", "时限 µs")
	budget.name = "Budget"
	budget.max_value = 500000
	budget.value = 16000
	settings.add_child(budget)
	cache.button_pressed = true
	experts.button_pressed = true
	_label(settings, cache, "Cache", "缓存")
	_label(settings, experts, "Experts", "专家")
	experimental.name = "Experimental"
	_label(settings, experimental, "Experimental phrasing", "实验性语句理解")
	experimental.toggled.connect(_policy_changed.bind(experimental))
	scoped.name = "Scoped"
	_label(settings, scoped, "Clause scope", "分句判断")
	scoped.toggled.connect(_policy_changed.bind(scoped))
	grounded.name = "Grounded"
	_label(settings, grounded, "Grounded turns", "意图与现场")
	grounded.toggled.connect(_policy_changed.bind(grounded))
	scene_turns.name = "Scene"
	_label(settings, scene_turns, "Scene turns", "场景理解")
	scene_turns.toggled.connect(_policy_changed.bind(scene_turns))
	_button(settings, "ResetCache", "Clear cache", "清空缓存", _cold_start)
	settings.add_child(VSeparator.new())
	_button(settings, "Open", "Open JSON", "打开记录", _open)
	_button(settings, "Save", "Save trace", "保存记录", _save_trace)
	_button(settings, "Candidate", "New test case", "新建用例", _request_draft)

	vote_bar = _row(true)
	_label(vote_bar, reuse_votes, "Replay recorded votes", "回放已记录投票")
	_label(vote_bar, Label.new(), "Score floor", "最低分")
	floor_score.min_value = 0.01
	floor_score.max_value = 1.0
	floor_score.step = 0.01
	floor_score.value = 0.75
	vote_bar.add_child(floor_score)
	_label(vote_bar, Label.new(), "Local gate only · no model inference", "只重算本地门槛，不调用模型")

	summary.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	add_child(summary)
	var split := HSplitContainer.new()
	split.size_flags_vertical = SIZE_EXPAND_FILL
	split.custom_minimum_size.y = 152 * _scale
	add_child(split)
	var navigation := VBoxContainer.new()
	navigation.size_flags_horizontal = SIZE_EXPAND_FILL
	navigation.size_flags_stretch_ratio = 0.9
	split.add_child(navigation)
	stages.name = "Stages"
	stages.columns = 3
	stages.hide_root = true
	stages.column_titles_visible = true
	stages.set_column_expand_ratio(0, 2)
	for i in 3:
		stages.set_column_custom_minimum_width(i, roundi(_scale * (96 if i == 0 else 78)))
	stages.select_mode = Tree.SELECT_ROW
	stages.size_flags_vertical = SIZE_EXPAND_FILL
	stages.item_selected.connect(_select_stage)
	navigation.add_child(stages)
	bars.custom_minimum_size.y = 18 * _scale
	bars.picked.connect(_pick_bar)
	navigation.add_child(bars)
	var controls := HBoxContainer.new()
	navigation.add_child(controls)
	_button(controls, "Back", "Previous", "上一步", _step.bind(-1))
	_button(controls, "Next", "Next", "下一步", _step.bind(1))
	details.name = "Evidence"
	details.selection_enabled = true
	details.add_theme_constant_override("line_separation", roundi(2 * _scale))
	details.size_flags_horizontal = SIZE_EXPAND_FILL
	details.custom_minimum_size.x = 150 * _scale
	split.add_child(details)
	status.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	add_child(status)
	_dialogs()
	_translate()
	_draw_rows()


func _dialogs() -> void:
	open_file.access = FileDialog.ACCESS_FILESYSTEM
	open_file.file_mode = FileDialog.FILE_MODE_OPEN_FILE
	open_file.filters = PackedStringArray(["*.json ; JSON"])
	open_file.file_selected.connect(_read_file)
	add_child(open_file)
	var form := VBoxContainer.new()
	draft.add_child(form)
	_label(form, Label.new(), "Expected decision", "期望行为")
	for route in ROUTES:
		expected.add_item(route)
	expected.item_selected.connect(_draft_changed)
	target.item_selected.connect(_draft_changed)
	form.add_child(expected)
	_label(form, Label.new(), "Expected target", "期望目标")
	form.add_child(target)
	_label(form, Label.new(), "Includes the input and scene context. Review before training.", "包含原话及场景上下文。训练前需人工审核。")
	draft.confirmed.connect(_save_case)
	add_child(draft)


func _locale() -> void:
	if prompt.text == EXAMPLES[int(zh)] and original.is_empty():
		prompt.text = EXAMPLES[int(not zh)]
	zh = not zh
	_translate()
	_draw_rows()


func _translate() -> void:
	for node in _labels:
		node.text = _labels[node][int(zh)]
	prompt.placeholder_text = _t("Try a request in English or Chinese", "输入中英文口令")
	budget.tooltip_text = _t("0–500000 microseconds. 0 skips expert review.", "0 至 500000 微秒，0 跳过专家复核。")
	experts.tooltip_text = _t("Allow a review request. Studio does not load weights.", "允许提出复核请求。面板不会加载模型权重。")
	scene_turns.tooltip_text = _t("Try Scene to compare spoken requests and corrections against the current room.",
			"选择场景理解，检查口头请求和改口在当前房间里指向哪个对象。")
	bars.tooltip_text = _t("Stage cost · first run above replay. Click a segment to inspect it.",
			"阶段耗时。上面是原始记录，下面是重放。点击色块查看该阶段。")
	prompt.tooltip_text = _t("Inspect uses the two-umbrella scene or an imported context. Replay uses the recorded scene.",
			"分析使用双伞场景或导入的上下文，重放始终使用记录中的场景。")
	for i in 3:
		stages.set_column_title(i, [_t("Stage", "阶段"), _t("First µs", "原始 µs"), _t("Replay µs", "重放 µs")][i])
	open_file.title = _t("Open a trace or draft", "打开调试记录或用例草稿")
	draft.title = _t("Save a local regression draft", "保存本地回归测试草稿")
	draft.ok_button_text = _t("Save draft", "保存草稿")
	draft.cancel_button_text = _t("Cancel", "取消")
	_note(_t("Inspect uses Mei’s red and blue umbrellas. Replay keeps the recorded input and context.",
			"分析使用小梅的红蓝双伞场景。重放保留原始输入和上下文。"))


func _note(message: String) -> void:
	status.text = message
	status.tooltip_text = message


func _prompt_changed(text: String) -> void:
	var dirty: bool = not original.is_empty() and text != original.input
	for key in ["Replay", "Save", "Candidate"]:
		find_child(key, true, false).disabled = original.is_empty() or dirty
	if dirty:
		_note(_t("Showing the last trace. Inspect the edited input before replay or export.",
				"当前显示上次记录。请先分析修改后的输入，再重放或导出。"))
	elif not original.is_empty():
		_note(_t("Ready to replay.", "可以重放。"))


func _settings() -> Dictionary:
	return {"budget_us": int(budget.value), "cache": cache.button_pressed, "experts": experts.button_pressed}


func _policy() -> String:
	if scene_turns.button_pressed:
		return "scene"
	if grounded.button_pressed:
		return "grounded"
	return "scoped" if scoped.button_pressed else ("responsive" if experimental.button_pressed else "refined")


func _policy_changed(enabled: bool, selected: CheckBox) -> void:
	if enabled:
		for other in [experimental,scoped,grounded,scene_turns]:
			if other != selected:
				other.set_pressed_no_signal(false)
	_cold_start()
	var policy := _policy()
	reuse_votes.button_pressed = false
	reuse_votes.disabled = policy != original.get("policy", "refined")
	if not original.is_empty() and prompt.text == original.input:
		replay()


func _cold_start() -> void:
	if scene_turns.button_pressed:
		runtime = SceneTurns.new()
	elif grounded.button_pressed:
		runtime = Grounded.new()
	else:
		runtime = Scoped.new() if scoped.button_pressed else (Experimental.new() if experimental.button_pressed else Adaptive.new())
		(runtime as Adaptive).load_profile()
	_note(_t("Studio cache cleared. Replay for a cold comparison.", "缓存已清空。重放即可比较冷启动。"))


func inspect() -> void:
	if not Adaptive.valid_input(prompt.text):
		_note(_t("Enter plain text, up to 256 UTF-16 units.", "请输入纯文本，最长 256 个 UTF-16 单元。"))
		return
	var context: Dictionary = imported_context if keep_scene.button_pressed and not imported_context.is_empty() else LAB
	var trace: Dictionary = runtime.decide(prompt.text, context.duplicate(true), _settings())
	trace.policy = _policy()
	if not _valid(trace):
		_note(_t("No usable decision trace.", "未得到有效的决策记录。"))
		return
	_record(trace, false)


func _record(trace: Dictionary, from_file: bool) -> void:
	original = trace.duplicate(true)
	comparison = {}
	imported = from_file
	if imported:
		experimental.set_pressed_no_signal(original.get("policy") == "responsive")
		scoped.set_pressed_no_signal(original.get("policy") == "scoped")
		grounded.set_pressed_no_signal(original.get("policy") == "grounded")
		scene_turns.set_pressed_no_signal(original.get("policy") == "scene")
		_cold_start()
		imported_context = original.context.duplicate(true)
		keep_scene.visible = true
		keep_scene.button_pressed = true
	reuse_votes.button_pressed = false
	reuse_votes.disabled = false
	vote_bar.visible = imported and not original.votes.is_empty() and original.reason in ["consensus", "disagreement"]
	prompt.text = original.input
	_selected = 0
	_draw_rows()
	_note(_t("Loaded as data. Replay calculates a fresh decision locally.", "已载入外部数据，重放将在本地重新计算。") if imported
			else _t("Change the budget or expert settings, then replay to compare.", "调整时限、缓存或专家选项后，重放查看差异。"))


func replay() -> void:
	if prompt.text != original.get("input", "") or original.is_empty():
		_note(_t("Inspect the edited input before replaying.", "请先分析新输入，再进行重放。"))
		return
	# No callables, model paths or runtime options from imported data cross this boundary.
	var trace: Dictionary = runtime.decide(original.input, original.context.duplicate(true), _settings())
	trace.policy = _policy()
	if trace.get("decision") == "review" and trace.policy == original.get("policy", "refined") and vote_bar.visible and reuse_votes.button_pressed:
		var thresholds := {}
		var evidence: Array = original.votes.duplicate(true)
		for vote in evidence:
			thresholds[vote.expert] = floor_score.value
			vote.us = 0
		trace = runtime.finish(trace.ticket, original.context.duplicate(true), evidence, thresholds)
		trace.policy = _policy()
		trace.reused_votes = true
		trace.vote_floor = floor_score.value
	if not _valid(trace):
		_note(_t("Replay failed. Previous trace retained.", "重放失败，已保留原记录。"))
		return
	comparison = trace.duplicate(true)
	_draw_rows()
	var delta := int(comparison.elapsed_us) - int(original.elapsed_us)
	if imported:
		_note(_t("Imported vs. local. Replay timing excludes model inference.",
				"导入记录与本地决策对比。重放耗时不含模型推理。"))
	else:
		_note(_t("Replay − original", "重放减原始") + "   %+d µs    ·    " % delta +
				_t("One observation. Use a benchmark for timing claims.", "单次观测，性能结论请用多轮基准。"))


func _active() -> Dictionary:
	return comparison if not comparison.is_empty() else original


func _describe(trace: Dictionary) -> String:
	var label := _t("Experimental · ", "实验 · ") if trace.get("policy") == "responsive" else _t("Standard · ", "标准 · ")
	if trace.get("policy") == "scoped":
		label = _t("Scoped · ", "分句 · ")
	if trace.get("policy") == "grounded":
		label = _t("Grounded · ", "现场 · ")
	if trace.get("policy") == "scene":
		label = _t("Scene · ", "场景理解 · ")
	label += str(trace.decision)
	if not trace.target.is_empty():
		label += " → " + trace.target
	label += "   ·   %d µs" % int(trace.elapsed_us)
	if trace.cache_hit:
		label += _t("   ·   cache hit", "   ·   缓存命中")
	if trace.get("reused_votes") == true:
		label += _t("   ·   recorded votes", "   ·   历史投票")
	return label


func _draw_rows() -> void:
	var exists := not original.is_empty()
	_prompt_changed(prompt.text)
	var current := _active()
	var accent := get_theme_color("accent_color", "Editor") if has_theme_color("accent_color", "Editor") else Color("79d2c1")
	if summary.get_theme_color("font_color").get_luminance() < 0.45:
		accent = accent.darkened(0.36)
	summary.add_theme_color_override("font_color", accent)
	bars.visible = exists
	bars.chosen = accent
	bars.rows = [original.get("stages", [])]
	if not comparison.is_empty():
		bars.rows.append(comparison.stages)
	summary.text = _t("Preview only", "仅预览")
	if exists:
		summary.text += "    /    " + _describe(current) + "    /    " + str(current.reason)
		if current.requires_confirmation:
			summary.text += _t("    /    confirmation required", "    /    需确认")
	summary.tooltip_text = summary.text
	stages.clear()
	var root := stages.create_item()
	_lines = []
	# Match by stage name and occurrence, including paths skipped by a warm cache.
	for side in 2:
		for event in [original, comparison][side].get("stages", []):
			var line := _lines.size()
			if side == 1:
				for j in _lines.size():
					if _lines[j][1] == null and _lines[j][0] != null and _lines[j][0].stage == event.stage:
						line = j
						break
			if line == _lines.size():
				_lines.append([null, null])
			_lines[line][side] = event
	for i in _lines.size():
		var item := stages.create_item(root)
		item.set_metadata(0, i)
		var pair: Array = _lines[i]
		var stage: Dictionary = pair[0] if pair[0] != null else pair[1]
		item.set_text(0, str(stage.stage))
		for side in 2:
			item.set_text(side + 1, "—" if pair[side] == null else str(int(pair[side].us)))
			item.set_text_alignment(side + 1, HORIZONTAL_ALIGNMENT_RIGHT)
		if not comparison.is_empty() and (pair[0] == null or pair[1] == null or pair[0].result != pair[1].result):
			item.set_text(0, "Δ  " + str(stage.stage))
			item.set_custom_color(0, accent)
	_step(0)


func _step(offset: int) -> void:
	_selected = clampi(_selected + offset, 0, maxi(0, _lines.size() - 1))
	find_child("Back", true, false).disabled = _selected <= 0
	find_child("Next", true, false).disabled = _selected >= _lines.size() - 1
	bars.focus = [] if _lines.is_empty() else _lines[_selected]
	bars.queue_redraw()
	if not _lines.is_empty():
		var item := stages.get_root().get_child(_selected)
		if stages.get_selected() != item:
			item.select(0)
			stages.scroll_to_item(item)
	_show_details()


func _pick_bar(stage: Dictionary) -> void:
	for i in _lines.size():
		if is_same(_lines[i][0], stage) or is_same(_lines[i][1], stage):
			_step(i - _selected)
			return


func _select_stage() -> void:
	var item := stages.get_selected()
	if item:
		_selected = item.get_metadata(0)
		_step(0)


func _show_details() -> void:
	details.clear()
	if original.is_empty():
		details.add_text(_t("Choose Inspect to trace a change of mind.\n\nNothing in this panel executes a game action.",
				"点击「分析」查看玩家改口后的判断过程。\n\n面板不会执行任何游戏动作。"))
		return
	var traces := [original, comparison]
	# Put both decisions above the fold, even when the first has a long vote list.
	for side in 2:
		var trace: Dictionary = traces[side]
		if trace.is_empty():
			continue
		if side > 0:
			details.newline()
		details.push_color(summary.get_theme_color("font_color"))
		var heading := _t("Imported", "导入") if imported else _t("Original", "原始")
		details.add_text((_t("Replay", "重放") if side else heading) + "   ·   " + _describe(trace))
		details.pop()
		details.newline()
		if not _lines.is_empty():
			var event: Variant = _lines[_selected][side]
			details.add_text(_t("Skipped", "跳过") if event == null else "%s   →   %s" % [event.stage, event.result])
			details.newline()
		details.add_text(_t("Reason", "依据") + "   " + trace.reason + "   ·   " +
				(_t("Needs confirmation", "需确认") if trace.requires_confirmation else _t("Preview only", "仅预览")))
		details.newline()
	for side in 2:
		var trace: Dictionary = traces[side]
		if trace.is_empty():
			continue
		details.newline()
		details.push_color(summary.get_theme_color("font_color"))
		details.add_text(_t("Replay", "重放") if side else _t("Original", "原始"))
		details.pop()
		details.newline()
		var votes := PackedStringArray()
		for vote in trace.votes:
			votes.append("%s → %s (%.3f)" % [vote.expert, vote.target, vote.score])
		details.add_text(_t("Experts", "专家") + "   " + ("   /   ".join(votes) if votes else "—"))
		details.newline()
		var cfg: Dictionary = trace.options
		details.add_text("%d µs    %s %s    %s %s" % [int(cfg.budget_us), _t("Cache", "缓存"),
				_on_off(cfg.cache), _t("Experts", "专家"), _on_off(cfg.experts)])
		details.newline()
		if trace.get("reused_votes", false):
			details.add_text(_t("Score floor", "最低分") + "   %.2f" % trace.vote_floor)
			details.newline()
		for op in trace.operations:
			details.add_text(JSON.stringify(op))
			details.newline()
	details.add_text(_t("Input", "输入") + "   " + original.input + "\n" + JSON.stringify(original.context))
	details.scroll_to_line(0)


func _on_off(value: bool) -> String:
	return _t("on", "开") if value else _t("off", "关")


func _open() -> void:
	if DirAccess.dir_exists_absolute(OUTPUT):
		open_file.current_dir = ProjectSettings.globalize_path(OUTPUT)
	open_file.popup_centered_ratio(0.7)


func _read_file(path: String) -> void:
	if path.get_extension().to_lower() == "json":
		var file := FileAccess.open(path, FileAccess.READ)
		var length := file.get_length() if file != null else 0
		if length > 0 and length <= LIMIT:
			var data := file.get_buffer(length)
			if data.size() == length and file.get_length() == length and load_trace_json(data.get_string_from_utf8()):
				return
	_note(_t("Cannot open trace. Use a valid v1 JSON file up to 64 KiB.",
			"无法打开。请选择 64 KiB 以内的有效 v1 JSON 记录。"))


func load_trace_json(source: String) -> bool:
	if source.to_utf8_buffer().size() > LIMIT:
		return false
	var parsed := JSON.new()
	if parsed.parse(source) != OK or not parsed.data is Dictionary or not _bounded(parsed.data):
		return false
	var data: Dictionary = parsed.data
	if data.get("kind") == "gamecue.regression":
		if data.get("version") != 1 or not data.get("trace") is Dictionary:
			return false
		data = data.trace
	if not _valid(data):
		return false
	_record(data, true)
	return true


static func _text(value: Variant, max_length := 128) -> bool:
	if not value is String or value.length() > max_length:
		return false
	for i in value.length():
		var c: int = value.unicode_at(i)
		if c < 32 or c == 127 or (c >= 0x2028 and c <= 0x202e) or (c >= 0x2066 and c <= 0x2069):
			return false
	return true


static func _number(value: Variant) -> bool:
	return (value is float or value is int) and is_finite(value)


static func _bounded(value: Variant, depth := 0) -> bool:
	if depth > 10:
		return false
	if value is Array or value is Dictionary:
		if value.size() > 64:
			return false
		for key in value:
			if value is Dictionary and not _text(key):
				return false
			if not _bounded(value[key] if value is Dictionary else key, depth + 1):
				return false
	if value is String:
		return _text(value, 512)
	return not (value is float and not is_finite(value))


static func _whole(value: Variant, cap := 2147483647) -> bool:
	return _number(value) and value >= 0 and value <= cap and value == int(value)


static func _valid(data: Dictionary) -> bool:
	if data.get("version") != 1 or not data.get("input") is String or not Adaptive.valid_input(data.input):
		return false
	if data.has("policy") and data.policy not in ["refined","responsive","scoped","grounded","scene"]:
		return false
	if data.get("decision") not in ROUTES or not _text(data.get("target")) or not _text(data.get("reason"), 512):
		return false
	if not _whole(data.get("elapsed_us")) or not data.get("cache_hit") is bool or not data.get("requires_confirmation") is bool:
		return false
	if not data.get("options") is Dictionary or not data.get("context") is Dictionary:
		return false
	var cfg: Dictionary = data.options
	if not _whole(cfg.get("budget_us"), 500000) or not cfg.get("cache") is bool or not cfg.get("experts") is bool:
		return false
	if data.get("policy") in ["grounded","scene"] and not Grounded.valid_scene(data.context):
		return false
	if not Adaptive.valid_context(data.context) or not data.get("reused_votes", false) is bool:
		return false
	if data.get("reused_votes", false) and (not _number(data.get("vote_floor")) or data.vote_floor <= 0 or data.vote_floor > 1):
		return false
	for key in ["stages", "votes", "operations"]:
		if not data.get(key) is Array or data[key].size() > 64:
			return false
		for row in data[key]:
			if not row is Dictionary:
				return false
	for stage in data.stages:
		if not _text(stage.get("stage")) or not _text(stage.get("result"), 512) or not _whole(stage.get("us")):
			return false
	if data.votes.size() > 5:
		return false
	for vote in data.votes:
		if not _text(vote.get("expert"), 64) or not _text(vote.get("target"), 64):
			return false
		if not _number(vote.get("score")) or vote.score < 0 or vote.score > 1:
			return false
	return true


func _request_draft() -> void:
	target.clear()
	target.add_item(_t("No target", "无目标"))
	for group in ["targets", "actions"]:
		for entry in original.context.get(group, []):
			target.add_item(entry.id)
	expected.select(-1)
	_draft_changed(-1)
	draft.popup_centered()


func _draft_changed(_index: int) -> void:
	var decision: String = "" if expected.selected == -1 else ROUTES[expected.selected]
	target.disabled = decision not in ["propose", "defer", "review"]
	if target.disabled:
		target.select(0)
	draft.get_ok_button().disabled = decision.is_empty() or (not target.disabled and target.selected < 1)


func _save_case() -> String:
	_draft_changed(-1)
	if draft.get_ok_button().disabled:
		return ""
	var label := {"decision": ROUTES[expected.selected],
			"target": target.get_item_text(target.selected) if target.selected > 0 else ""}
	return _write({"version": 1, "kind": "gamecue.regression", "approved": false, "expected": label,
			"trace": _active()}, ".draft.json")


func _save_trace() -> String:
	return _write(_active(), ".local.json")


func _write(data: Dictionary, suffix: String) -> String:
	var json := JSON.stringify(data, "", true, true)
	if data.is_empty() or json.to_utf8_buffer().size() > LIMIT:
		_note(_t("Empty or too large to save.", "记录为空或过大，无法保存。"))
		return ""
	if DirAccess.make_dir_recursive_absolute(OUTPUT) != OK:
		_note(_t("Cannot create the output folder.", "无法创建输出目录。"))
		return ""
	var path := "%s/%d-%d%s" % [OUTPUT, int(Time.get_unix_time_from_system()), Time.get_ticks_usec(), suffix]
	if not FileAccess.file_exists(path):
		var file := FileAccess.open(path, FileAccess.WRITE)
		if file != null:
			file.store_string(json)
			file.flush()
			if file.get_error() == OK:
				_note(_t("Saved   ", "已保存   ") + ProjectSettings.globalize_path(path))
				return path
	_note(_t("Could not save this record.", "无法保存记录。"))
	return ""
