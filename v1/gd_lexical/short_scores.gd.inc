		# 128 * (32 * 7 + 13) = 30336. Both signed 16-bit digits fit even
		# at the largest possible int8 weight. Wider sequences use the original path.
		if tokens.size() <= 32:
			var keys := PackedInt64Array()
			# The start token contributes fixed votes to BASE. Keep its history.
			var a0 := 0
			var b0 := 1
			var c0 := 0
			var d0 := 20
			var num_verbs := 0
			var num_nouns := 0
			for i in range(1,tokens.size()-1):
				var code := tokens[i]
				var word := code & 4095
				var role := code >> 12
				if word:
					keys.append(word)
					if b0:
						keys.append(b0*4096+word)
						if a0:
							keys.append((a0*4096+b0)*4096+word)
					if role < 1 or role > 3:
						keys.append(BLOCK+(num_verbs*3+num_nouns+1)*4096+word)
				a0 = b0
				b0 = word
				if role:
					if role == 1 and num_verbs < 2:
						num_verbs += 1
					if role == 2 and num_nouns < 2:
						num_nouns += 1
					keys.append(BLOCK+100000+c0*1024+d0*32+role)
					keys.append(BLOCK+150000+d0*32+role)
					c0 = d0
					d0 = role
			# Only the end-token terms that depend on earlier tokens remain.
			if b0:
				keys.append(b0*4096+2)
				if a0:
					keys.append((a0*4096+b0)*4096+2)
			keys.append(BLOCK+100021+c0*1024+d0*32)
			keys.append(BLOCK+150021+d0*32)
			var pattern := num_nouns+3*num_verbs+9*int(shared)
			var width := mini(5,(tokens.size()-2)>>2)
			var total: Vector4i = BASE[phase*36+pattern*2+int("?" in text)]
			total += BASE[108+pattern*6+width]
			total += BASE[216+phase*6+width]
			# All remaining repeated keys have equal weights. Count them once.
			keys.sort()
			var last := -1
			for key: int in keys:
				if key != last:
					last = key
					total += _offsets.get(key,Vector4i.ZERO)
