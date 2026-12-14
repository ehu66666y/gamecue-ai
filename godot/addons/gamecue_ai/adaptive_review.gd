extends RefCounted
## Optional worker. Call poll() on the game thread. A timed-out job owns its
## handle until joined. Never block new input on a worker that is still running.
const Reader := preload("res://addons/gamecue_ai/local_reader.gd")
const NATIVE := "GameCueNative"
var _thread := Thread.new()
var _until := 0
var _ticket := -1
var _anchors := []
var _anchor_key := ""


static func _embedding(text: String, deadline: int) -> Array:
	var left := deadline-Time.get_ticks_usec()
	if left<=0:
		return []
	var raw: String = ClassDB.class_call_static(NATIVE,"dispatch","panel",text,"0",str(mini(left,2000000)))
	if raw.is_empty():
		return []
	var parsed: Variant = JSON.parse_string(raw)
	return parsed[0] if parsed is Array and parsed.size()==1 and parsed[0] is Array else []


static func _similarity(a: Array, b: Array) -> float:
	if a.size()!=b.size() or a.is_empty():
		return -2.0
	var x := PackedFloat32Array(a)
	var y := PackedFloat32Array(b)
	var s := 0.0
	var xx := 0.0
	var yy := 0.0
	for i in x.size():
		s += x[i]*y[i]
		xx += x[i]*x[i]
		yy += y[i]*y[i]
	return s/sqrt(xx*yy) if xx>0 and yy>0 else -2.0


static func _run(text: String, target: String, prompt: String, labels: Array, cached: Array, deadline: int, use_decoder: bool, warm: bool) -> Dictionary:
	var votes := []
	var stages := []
	var limits := {}
	var t := Time.get_ticks_usec()
	var anchors := cached
	if anchors.is_empty():
		for label in labels:
			var v := _embedding(label,deadline)
			if v.is_empty():
				return {}
			anchors.append(v)
		stages.append({"stage":"prefetch","result":"anchors","us":Time.get_ticks_usec()-t})
	if warm:
		return {"anchors":anchors}
	t = Time.get_ticks_usec()
	var vector := _embedding(text,deadline)
	if vector.is_empty():
		return {}
	# Cosine similarity on raw pooled embeddings. Separation is not accuracy.
	var pos := _similarity(vector,anchors[0])
	var neg := _similarity(vector,anchors[1])
	if minf(pos,neg)<-1.01 or not is_finite(pos-neg):
		return {}
	var delta := pos-neg
	var fast := delta>=0.18 and pos>=0.68
	var reject := delta<=-0.10
	var confident := fast or reject
	var mark := Time.get_ticks_usec()
	if confident or not use_decoder:
		votes.append({"expert":"encoder","target":target if delta>0 else "unknown","score":clampf(0.5+delta,0.0,1.0),"us":mark-t})
		limits.encoder = 0.68 if fast or reject else 0.62
	else:
		stages.append({"stage":"encoder","result":"abstain (%+.3f)"%delta,"us":mark-t})
		var left := int((deadline-mark)/1000)
		if left>0:
			var answer := Reader.score(prompt,text,["actor.near","unknown"],left)
			if not answer.is_empty():
				stages.append({"stage":"kv","result":"prefix" if answer.get("cached",false) else "prefill","us":0})
				votes.append({"expert":"decoder","target":target if answer.id=="actor.near" else "unknown","score":1.0/(1.0+exp(-answer.margin)),"us":Time.get_ticks_usec()-mark})
		limits.decoder = 0.817574476
	return {"anchors":anchors,"votes":votes,"calibration":limits,"stages":stages}


func begin(ticket: int, text: String, target: String, prompt: String, labels: Array, model_key: String, remaining_us: int, decoder: bool, warm := false) -> bool:
	if _thread.is_started() or ticket<0 or remaining_us<=0 or remaining_us>2000000 or not ClassDB.class_exists(NATIVE):
		return false
	if labels.size()!=2 or not Reader.Rules.plain(labels[0],256) or not Reader.Rules.plain(labels[1],256) or not Reader.Rules.plain(text,256) or not Reader.Rules.valid_id(target,64) or model_key.is_empty():
		return false
	var key := JSON.stringify([model_key,labels])
	if _anchor_key!=key:
		_anchors = []
		_anchor_key = key
	_ticket = ticket
	_until = Time.get_ticks_usec()+remaining_us
	var err := _thread.start(_run.bind(text,target,prompt,labels.duplicate(),_anchors.duplicate(),_until,decoder,warm))
	if err!=OK:
		_ticket = -1
	return err==OK


func cancel() -> void:
	_ticket = -1


func poll() -> Dictionary:
	if not _thread.is_started():
		return {}
	var expired := Time.get_ticks_usec()>=_until
	if _thread.is_alive():
		if expired and _ticket>=0:
			var old := _ticket
			cancel()
			return {"ticket":old,"timeout":true}
		return {}
	var result: Dictionary = _thread.wait_to_finish()
	var ticket := _ticket
	cancel()
	if ticket<0:
		return {}
	if expired:
		return {"ticket":ticket,"timeout":true}
	if result.has("anchors"):
		_anchors = result.anchors
		result.erase("anchors")
	result.ticket = ticket
	return result


func close() -> void:
	cancel()
	if _thread.is_started():
		_thread.wait_to_finish()
	_anchors = []
