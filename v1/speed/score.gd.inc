	# _terms emits activation <= 2 apart from two 3s and one 4. Thus
	# even 125 distinct features have total magnitude <= 254. Each digit
	# stays inside +/-32512. Both the signed digit and its packed 32-bit
	# pair are in range, and the order of floating point scaling is unchanged.
	if not same and roles and not edits and features.size() <= 125 and not _first.is_empty() and is_same(_roles.get_script(), preload("role_model.gd")):
		var first := Vector4i.ZERO
		var second := Vector4i.ZERO
		for feature: int in features:
			var magnitude: int = features[feature]
			var front: Vector4i = _first.get(feature,Vector4i.ZERO)
			var back: Vector4i = _second.get(feature,Vector4i.ZERO)
			first += front * magnitude
			second += back * magnitude
		var a := ((first.x+32768)&65535)-32768
		var b := ((first.y+32768)&65535)-32768
		var c := ((first.z+32768)&65535)-32768
		var d := ((first.w+32768)&65535)-32768
		var e := ((second.x+32768)&65535)-32768
		output[0] = a*1000.0/_plain
		output[1] = ((first.x-a)>>16)*1000.0/_plain
		output[2] = b*1000.0/_plain
		output[3] = ((first.y-b)>>16)*1000.0/_plain
		output[4] = c*1000.0/_plain
		output[5] = ((first.z-c)>>16)*1000.0/_contrast
		output[6] = d*1000.0/_contrast
		output[7] = ((first.w-d)>>16)*1000.0/_contrast
		output[8] = e*1000.0/_contrast
		output[9] = ((second.x-e)>>16)*1000.0/_contrast
		scratch._base = output.duplicate()
		var f := ((second.y+32768)&65535)-32768
		var g := ((second.z+32768)&65535)-32768
		output[10] = f*1000.0/_roles._scale
		output[11] = ((second.y-f)>>16)*1000.0/_roles._scale
		output[12] = g*1000.0/_roles._scale
		output[13] = ((second.z-g)>>16)*1000.0/_roles._scale
		output[14] = second.w*1000.0/_roles._scale
		return output
