extends SceneTree
const Heads := preload("res://addons/gamecue_ai/behavior_heads.gd")
const AXES := ["intensity", "urgency", "spatialDelta"]
var checks := 0
var failures := 0
var h := Heads.new()


func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		printerr("FAIL: ", label)


func _event(ms: int, cue: String, subject := "guest") -> Dictionary:
	return {"ms": ms, "visible": true, "cue": cue, "subject": subject}


func _pair(t: int) -> Array:
	return [_event(t - 400, "need"), _event(t, "look_back")]


func _prompts() -> void:
	check(h.suggest(_pair(500), 500) and h.pending(500), "offer is optional and pending")
	check(not h.suggest(_pair(500), 501, 0) and h.pending(2299), "no repeats during display")
	check(not h.pending(2300), "offer expires")
	check(not h.suggest(_pair(7000), 7000), "same actor cooldown")
	check(h.suggest(_pair(10500), 10500), "cooldown boundary")
	h.cancel()
	check(not h.pending(10500) and not h.suggest(_pair(10500), 10500, 0), "revocation consumes old evidence")
	check(h.suggest(_pair(11000), 11000, 0), "fresh evidence")
	h.silent = true
	check(not h.pending(11000) and not h.suggest(_pair(12000), 12000, 0), "silent revokes and suppresses")
	h.silent = false
	check(not h.suggest(_pair(12000), 12000, 0), "unmuting cannot replay")
	check(h.suggest(_pair(12500), 12500, 0) and not h.pending(12499) and not h.pending(12500), "clock rollback")
	for cue in ["cancel", "leave", "resolved"]:
		h.reset()
		check(h.suggest(_pair(500), 500) and not h.suggest([_event(500, cue)], 500) and not h.pending(500),
			"same tick " + cue)
	h.reset()
	var hidden := _pair(400)
	hidden[1].visible = false
	check(h.suggest(_pair(400), 400) and not h.suggest(hidden, 400) and not h.pending(400), "same tick visibility loss")
	h.reset()
	check(not h.suggest(hidden, 400), "cannot see look back")
	check(not h.suggest([_event(500, "need"), _event(900, "look_back", "other")], 900), "different subjects")
	check(not h.suggest([_event(910, "look_back"), _event(1310, "need")], 1310), "wrong order")
	check(not h.suggest([_event(1450, "need"), _event(1420, "look_back")], 1450), "time reversal")
	check(not h.suggest(_pair(2001), 2000), "future event")
	check(not h.suggest(_pair(2600), 5201), "three second cutoff")
	check(not h.suggest([_event(5300, "need"), _event(5390, "look_back")], 5390), "short burst")
	check(not h.suggest([_event(5400, "need"), _event(5800, "other")], 5800), "unknown cue")
	var crowded := []
	crowded.resize(33)
	check(not h.suggest(crowded, 5900), "bounded input")
	h.reset()
	check(h.suggest(_pair(400), 400) and h.suggest(_pair(10400), 10400), "idle interval needs no polling")


func _axes() -> void:
	var near := h.modulate("慢慢靠近")
	check(absf(near.spatialDelta - 0.718523508) < 0.00001 and near.urgency < 0.2, "Chinese parity")
	var far := h.modulate("Step back NOW!")
	check(absf(far.intensity - 0.6845229) < 0.00001 and far.urgency == 1.0 and far.spatialDelta < -0.7,
		"English parity and clamp")
	check(h.modulate("move a little closer").spatialDelta < h.modulate("come closer").spatialDelta, "degree")
	check(h.modulate("轻轻放下").intensity < h.modulate("再用力点").intensity, "strength")
	var neutral := {"intensity": 0.5, "urgency": 0.5, "spatialDelta": 0.0}
	check(h.modulate("unknown knowledge") == neutral and h.modulate("now".repeat(80)) == neutral, "neutral fallback")
	for text in ["快点马上用力退后！", "慢慢轻轻小心靠近", "very much closer quickly", "further away a bit"]:
		var axes := h.modulate(text)
		check(axes.intensity >= 0 and axes.intensity <= 1 and axes.urgency >= 0 and axes.urgency <= 1
			and absf(axes.spatialDelta) <= 1, "bounds " + text)


# Optional repository-only cross-check. The packaged runtime never reads CSV.
func _validation() -> void:
	var folder := ProjectSettings.globalize_path("res://").path_join("../examples/behavior").simplify_path()
	var events := FileAccess.open(folder.path_join("events.csv"), FileAccess.READ)
	var phrases := FileAccess.open(folder.path_join("phrases.csv"), FileAccess.READ)
	check(events != null and phrases != null, "shared CSV files")
	if not events or not phrases:
		return
	var counts := [0, 0, 0, 0]
	while events.get_position() < events.get_length():
		var row := events.get_csv_line()
		if row[0] != "validation":
			continue
		var stream := []
		for entry in row[1].split("|"):
			stream.append(_event(int(entry.get_slice(":", 0)), entry.get_slice(":", 1)))
		h.reset()
		var answer := h.suggest(stream, stream[-1].ms)
		counts[(0 if answer else 2) + (0 if row[2] == "1" else 1)] += 1
	check(counts == [4, 1, 0, 5], "held-out TP, FP, FN, TN including known false invitation")
	var errors := [0.0, 0.0, 0.0]
	var n := 0
	while phrases.get_position() < phrases.get_length():
		var row := phrases.get_csv_line()
		if row[0] != "validation":
			continue
		var output := h.modulate(row[1])
		for i in 3:
			errors[i] += absf(output[AXES[i]] - float(row[i + 2]))
		n += 1
	check(n == 12, "held-out wording count")
	for i in 3:
		errors[i] /= maxi(1, n)
		check(absf(errors[i] - [0.023775, 0.014, 0.032215][i]) < 0.000001, "held-out MAE " + AXES[i])
	print("BEHAVIOR validation=", counts, " MAE=", errors)


func _initialize() -> void:
	check(not h.suggest(_pair(500), 500) and h.modulate("快点").urgency == 0.5, "no model")
	check(h.load_profile(), "load int8 profile")
	_prompts()
	_axes()
	if "--validation" in OS.get_cmdline_user_args():
		_validation()
	check(not h.load_profile("res://data/absent.json") and not h.suggest(_pair(500), 500), "failed reload clears model")
	print("GAMECUE_BEHAVIOR checks=%d failures=%d" % [checks, failures])
	quit(0 if failures == 0 else 1)
