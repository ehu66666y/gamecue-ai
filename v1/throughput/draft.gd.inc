var _topic_observation: Reader.Live.Observation
var _draft_observation: Reader.Live.Observation


func _start_read(previous: Reader.Live.Observation) -> Dictionary:
	if get_script().get_base_script() != null:
		return _snapshot()
	var frame := _observe_now()
	if frame.is_empty():
		return {}
	var live := _reader._live
	if not is_same(_reader.get_script(), Reader) or not is_same(live.get_script(), Reader.Live) or \
			live._in_callback or not live._dialogue_read.is_empty():
		return _checked(frame).duplicate(true)
	live._previous_observation = previous
	live._dialogue_read = frame
	var sample := live._dialogue_read
	if sample.is_empty():
		return {}
	_draft_observation = Reader.Live.Observation.new()
	_draft_observation.record = live
	live._dialogue_read = Reader.Live.EMPTY
	return sample.view
