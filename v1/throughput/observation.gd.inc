# Carry one validated value between the endpoints of a draft. The stored
# issuer is checked by the consumer before reading any data. Assigning a
# dictionary directly, including via Object.set(), cannot create a receipt.
class Observation extends RefCounted:
	var record: Variant:
		set(source):
			record = null
			if source is RefCounted:
				var owner: RefCounted = source
				var pair := [owner.get_script(), owner.get("_dialogue_read")]
				pair.make_read_only()
				record = pair


var _previous_observation: Observation


func _equivalent(source: Dictionary, previous: Observation) -> Dictionary:
	if not is_same(previous.get_script(), Observation) or get_script().get_base_script() != null:
		return EMPTY
	var record: Variant = previous.record
	if not record is Array or not is_same(record[0], get_script()):
		return EMPTY
	var sample: Dictionary = record[1]
	if sample.is_empty() or not is_same(sample.words, _known_words) or not is_same(sample.scene, _scene):
		return EMPTY
	# Older hosts may compare different Variant types by value. Use the
	# original validator unless native nested equality distinguishes them.
	if {"k":["x"]} == {"k":[&"x"]} or {"k":1} == {"k":1.0} or {"k":1} == {"k":true}:
		return EMPTY
	# Compare the entire new observation with our deeply immutable copy.
	# This also checks row order, all permissions, every alias and generation.
	# A permutation or a mismatch takes the original by-ID validation path.
	return sample if source == sample.frame else EMPTY
