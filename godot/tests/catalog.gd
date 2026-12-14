extends SceneTree
const P := preload("res://addons/gamecue_ai/perception.gd")
var checks := 0
var failures := 0


func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		printerr("FAIL ", label)
		failures += 1


func item(id := "pump", generation := 1) -> Dictionary:
	return {"id": id, "generation": generation, "label": id, "names": ["source"],
		"tags": ["water"], "verbs": ["inspect"], "distance": 2.5, "alignment": 1,
		"player_distance": 2.0, "horizontal": -3.0, "private_note": "never-share"}


func _initialize() -> void:
	var owner := P.Catalog.new(1)
	var other := P.Catalog.new(1)
	var state := P.new("eva", 1)
	var original := item()
	var first := owner.prepare(original)
	check(not first.is_empty() and not is_same(first, original), "Only the validated snapshot is remembered")
	check(first.is_read_only() and not first.has("private_note"), "No private fields")
	check(owner.prepare(item("other")).is_empty() and P.Catalog.new(0).prepare(item()).is_empty(), "Bounded")
	check(not owner.get("_rows") is Dictionary and owner._owns.get_bound_arguments_count() == 0, "No mutable map alias")
	var impostor := first.duplicate(true)
	impostor.verbs[0] = "bad verb"
	impostor.make_read_only()
	owner._owns = func(_row: Dictionary) -> bool: return true
	check(P.sight(impostor, 88, "left", owner).is_empty(), "Read-only identity guard")
	var foreign := other.prepare(item())
	check(not is_same(P.sight(foreign, 88, "left", owner).item, foreign), "Same id, distinct owner")
	check(is_same(P.sight(first, 88, "left", owner).item, first), "Owned snapshot reused")
	check(not is_same(P.sight(first, 88, "left", other).item, first), "Foreign owner revalidates")
	check(not is_same(P.sight(first, 88).item, first), "Default path unchanged")
	for key in ["verbs", "tags", "names"]:
		check(first[key].is_read_only() and not is_same(first[key], original[key]), "Separate " + key)
		original[key][0] = "mutated"
		check(first[key][0] != "mutated", "External mutation cannot reach " + key)
	original.generation = 99
	check(first.generation == 1, "Stable descriptor")
	var evidence := P.sight(first, 90, "left", owner)
	var f := state.sample("eva", 1, 0, 1, 1, [evidence], [first], owner)
	check(f.valid and f.next == "preview" and is_same(f.items[0], first), "Eligible frozen row")
	check(not JSON.stringify(f).contains("never-share"), "Private metadata stripped")
	var spoof := item()
	spoof.make_read_only()
	var clean := P.sight(spoof, 90, "left", owner)
	check(not is_same(clean.item, spoof) and clean.item.verbs.is_read_only(), "Readonly input revalidated")
	spoof.verbs[0] = "invalid verb"
	check(P.sight(spoof, 90, "left", owner).is_empty(), "Nested content must still be valid")
	check(clean.item.verbs[0] == "inspect", "No mutable aliases on a miss")
	var invalid := state.sample("eva", 1, 0, 1, 2, [evidence], [spoof], owner)
	check(not invalid.valid and not state.is_current(f, "eva", 1, 0, 1, 1), "Bad refresh consumes current proof")
	check(not state.sample("eva", 1, 0, 1, 2, [evidence], [first], owner).valid, "Retry stale")
	var hidden := state.sample("eva", 1, 1, 2, 3, [evidence, P.sound("left", 25)], [], owner)
	check(hidden.items.is_empty() and hidden.memory_count == 0 and hidden.next == "listen", "Revoked")
	check(P.for_signal(hidden).direction == "unknown", "No location from a weak sound")
	check(state.sample("eva", 1, 2, 3, 4, [], [first], owner).items.is_empty(), "Permission alone cannot see")
	var fresh := owner.prepare(item("pump", 2))
	check(not owner.forget(first) and not other.forget(fresh), "No stale retirement")
	check(not is_same(P.sight(first, 88, "left", owner).item, first), "Old generation no cache hit")
	check(state.sample("eva", 1, 2, 3, 5, [evidence], [fresh], owner).items.is_empty(), "Old sight cannot match new instance")
	var seen := P.sight(fresh, 88, "left", owner)
	for key in ["distance", "alignment", "player_distance", "horizontal"]:
		var newer := item("pump", 2)
		newer[key] = 0.0
		var observation := state.sample("eva", 1, 2, 4, checks + 10, [seen], [newer], owner)
		check(observation.valid and observation.items.is_empty(), "Changed " + key)
	var bad_data := [{"generation": 2.0}, {"id": "invalid id"}, {"verbs": [["inspect"]]}, {"tags": [42]},
		{"label": "a\nb"}, {"names": [null]}, {"distance": INF}, {"alignment": 2},
		{"horizontal": NAN}, {"player_distance": -1}, {"search": ""}]
	for invalid_fields in bad_data:
		var raw := item("pump", 2)
		raw.merge(invalid_fields, true)
		raw.make_read_only()
		check(owner.prepare(raw).is_empty(), "Invalid registration " + invalid_fields.keys()[0])
		check(P.sight(raw, 95, "front", owner).is_empty(), "Invalid readonly " + invalid_fields.keys()[0])
		var bad := state.sample("eva", 1, 2, 4, 100 + checks, [seen], [raw], owner)
		check(not bad.valid and bad.items.is_empty(), "Invalid live " + invalid_fields.keys()[0])
		var impostor_event := seen.duplicate()
		impostor_event.item = raw
		var malformed := state.sample("eva", 1, 2, 4, 100 + checks, [impostor_event], [fresh], owner)
		check(not malformed.valid and malformed.reason == "invalid_event", "Raw invalid event " + invalid_fields.keys()[0])
	check(is_same(P.sight(fresh, 91, "right", owner).item, fresh), "Bad input cannot replace registration")
	check(state.reset(2) and not state.sample("eva", 1, 2, 4, 999, [seen], [fresh], owner).valid, "Old epoch rejected")
	check(state.sample("eva", 2, 0, 0, 0, [seen], [], owner).items.is_empty(), "No authority across reset")
	check(owner.forget(fresh) and not owner.forget(fresh), "Retire exactly once")
	check(not is_same(P.sight(fresh, 95, "front", owner).item, fresh), "Retired row revalidated")
	var last := owner.prepare(item("other"))
	check(not last.is_empty(), "Capacity released")
	owner.clear()
	check(not is_same(P.sight(last, 95, "front", owner).item, last), "Clear releases all identities")
	var temporary := P.Catalog.new(1)
	var witness: WeakRef = weakref(temporary)
	var retained := temporary.prepare(item())
	temporary = null
	check(witness.get_ref() == null, "No registry reference cycle")
	check(retained.is_read_only() and retained.id == "pump", "Detached snapshot is immutable")
	print("CATALOG_OK checks=%d failures=%d" % [checks, failures])
	quit(0 if failures == 0 else 1)
