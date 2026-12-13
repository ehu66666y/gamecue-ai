extends RefCounted
## Sample only the requested channel. The host owns the clock, looping, gain and blending.
const Rules := preload("res://addons/gamecue_ai/rules.gd")
var _clips := {}


static func _whole(value: Variant, lower: int, upper: int) -> bool:
	return (value is float or value is int) and value >= lower and value <= upper and int(value) == value


func load_pack(pack: Dictionary) -> bool:
	if pack.get("version") != 1 or not pack.get("clips") is Array:
		return false
	if pack.clips.is_empty() or pack.clips.size() > 64:
		return false
	var next := {}
	var total := 0
	for clip in pack.clips:
		if not clip is Dictionary or not Rules.valid_id(clip.get("id"), 64) or next.has(clip.id):
			return false
		if not _whole(clip.get("durationMs"), 1, 60000) or not clip.get("channels") is Array:
			return false
		if clip.channels.is_empty() or clip.channels.size() > 64:
			return false
		var curves := {}
		for track in clip.channels:
			if not track is Dictionary or not Rules.valid_id(track.get("name"), 64) or curves.has(track.name):
				return false
			if not track.get("keys") is Array or track.keys.size() < 2 or track.keys.size() > 1024:
				return false
			total += track.keys.size()
			if total > 65536:
				return false
			var times := PackedInt32Array()
			var values := PackedFloat32Array()
			var previous := -1
			for point in track.keys:
				if not point is Dictionary or not _whole(point.get("ms"), previous + 1, int(clip.durationMs)):
					return false
				var v: Variant = point.get("value")
				if not (v is int or v is float) or not is_finite(v) or absf(v) > 1.0:
					return false
				previous = int(point.ms)
				times.append(previous)
				values.append(v)
			if times[0] != 0 or times[-1] != clip.durationMs:
				return false
			curves[track.name] = {"times": times, "values": values}
		next[clip.id] = {"length": clip.durationMs, "channels": curves}
	_clips = next
	return true


func duration_ms(id: String) -> int:
	return int(_clips[id].length) if _clips.has(id) else 0


## null identifies missing data or an out-of-range time, distinct from a valid neutral value.
func sample(id: String, channel: String, elapsed_ms: float) -> Variant:
	if not _clips.has(id) or not is_finite(elapsed_ms) or elapsed_ms < 0:
		return null
	var clip: Dictionary = _clips[id]
	if elapsed_ms > clip.length or not clip.channels.has(channel):
		return null
	var curve: Dictionary = clip.channels[channel]
	var times: PackedInt32Array = curve.times
	var values: PackedFloat32Array = curve.values
	var left := 0
	var right := times.size() - 1
	while right - left > 1:
		var mid := (left + right) >> 1
		if times[mid] > elapsed_ms:
			right = mid
		else:
			left = mid
	var t := (elapsed_ms - times[left]) / float(times[right] - times[left])
	return lerpf(values[left], values[right], t)
