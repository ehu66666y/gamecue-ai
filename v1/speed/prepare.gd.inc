	# Denser representation for simultaneous base and role scoring.
	# Weights are signed bytes from the two already validated model files.
	# Keep the wide accumulators for every other shape and for long inputs.
	if get_script().get_base_script() == null and _roles.ENABLED and is_same(_roles.get_script(), preload("role_model.gd")):
		for key: int in table:
			var pos: int = HEADER + WIDTH*(table[key] >> 2)
			_first[key] = Vector4i(
				source.decode_s8(pos+4) + (source.decode_s8(pos+5) << 16),
				source.decode_s8(pos+6) + (source.decode_s8(pos+7) << 16),
				source.decode_s8(pos+8) + (source.decode_s8(pos+9) << 16),
				source.decode_s8(pos+10) + (source.decode_s8(pos+11) << 16))
			_second[key] = Vector4i(source.decode_s8(pos+12) + (source.decode_s8(pos+13) << 16),0,0,0)
		var raw := _roles._bytes
		for key: int in _roles._offsets:
			var pos: int = _roles.HEADER + _roles.WIDTH*(_roles._offsets[key] >> 1)
			var tail: Vector4i = _second.get(key,Vector4i.ZERO)
			_second[key] = Vector4i(tail.x,
				raw.decode_s8(pos+4) + (raw.decode_s8(pos+5) << 16),
				raw.decode_s8(pos+6) + (raw.decode_s8(pos+7) << 16),
				raw.decode_s8(pos+8))
		_first.make_read_only()
		_second.make_read_only()
