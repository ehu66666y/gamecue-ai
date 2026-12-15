extends RefCounted
## Current actor-local samples only. No saved locations or hidden IDs.

const Live := preload("res://addons/gamecue_ai/live_commands.gd")


static func _number(value: Variant) -> bool:
	return (value is int or value is float) and absf(float(value)) <= 1e12


## Each point is [id, generation, x, y, z]. Units are shared with tolerance.
## Capture a defensive copy even when the host reuses mutable dictionaries.
static func capture(data: Variant, tick: int) -> Dictionary:
	if not data is Dictionary or not data.get("frame") is Dictionary or \
			not data.get("observed_at") is int or not data.get("expires") is int or \
			data.observed_at < 0 or data.observed_at > tick or data.expires <= tick or \
			not data.get("points") is Array or not data.get("references") is Array or \
			data.references.size() > 8:
		return {}
	var view := Live._view(data.frame)
	if view.is_empty() or data.points.size() > view.items.size():
		return {}
	var tolerance: Variant = data.get("tolerance",0.001)
	if not _number(tolerance) or tolerance < 0:
		return {}
	var positions := {}
	for p: Variant in data.points:
		if not p is Array or p.size() != 5 or not p[0] is String or not p[1] is int or \
				positions.has(p[0]) or not view.items.has(p[0]) or view.items[p[0]].generation != p[1] or \
				not _number(p[2]) or not _number(p[3]) or not _number(p[4]):
			return {}
		# GDScript floats are 64-bit even on single precision Vector3 builds.
		positions[p[0]] = [float(p[2]),float(p[3]),float(p[4])]
	var refs := []
	for id: Variant in data.references:
		if not id is String or not view.items.has(id) or id in refs:
			return {}
		refs.append(id)
	refs.sort()
	var snapshot := view.duplicate(true)
	return {"frame":{"actor":snapshot.actor,"revision":snapshot.revision,"items":snapshot.items.values()},
			"observed_at":data.observed_at, "expires":data.expires, "references":refs, "positions":positions,
			"tolerance":float(tolerance), "items":snapshot.items}


static func matches(a: Dictionary, b: Dictionary) -> bool:
	return not a.is_empty() and not b.is_empty() and a.observed_at == b.observed_at and \
			a.expires == b.expires and a.tolerance == b.tolerance and a.references == b.references and \
			a.frame.actor == b.frame.actor and a.frame.revision == b.frame.revision and \
			a.positions == b.positions and a.items == b.items


static func _result(reason: String, options := []) -> Dictionary:
	return {"reason":reason,"options":options}


static func resolve(bound: Dictionary, action: String, anchor: String) -> Dictionary:
	if bound.references.is_empty():
		return _result("missing_reference")
	if anchor != "" and anchor not in bound.references:
		return _result("unknown_reference")
	var refs: Array = bound.references if anchor == "" else [anchor]
	var agreed := []
	for id: String in refs:
		if not bound.positions.has(id):
			return _result("need_position")
		var origin: Array = bound.positions[id]
		var candidates := {}
		var best := INF
		for item: Dictionary in bound.frame.items:
			if id == item.id or action not in item.verbs:
				continue
			if not bound.positions.has(item.id):
				return _result("need_position")
			var p: Array = bound.positions[item.id]
			var x: float = origin[0] - p[0]
			var y: float = origin[1] - p[1]
			var z: float = origin[2] - p[2]
			var d := sqrt(x*x+y*y+z*z)
			candidates[item.id] = d
			best = minf(best,d)
		if candidates.is_empty():
			return _result("no_candidate")
		var nearest := []
		for key: String in candidates:
			if candidates[key] - best <= bound.tolerance:
				nearest.append(key)
		nearest.sort()
		if not agreed.is_empty() and agreed != nearest:
			return _result("which_reference",refs)
		agreed = nearest
	if agreed.size() > 8:
		return _result("narrow_scope")
	return _result("relative_nearest" if agreed.size() == 1 else "which_object", agreed)
