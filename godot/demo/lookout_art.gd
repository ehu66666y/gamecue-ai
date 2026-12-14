extends Node2D
## Cutaway in the room's 1000 × 286 design coordinates. It is intentionally a
## spectator view. Neither the artwork nor its highlights supply observations.
const Room := preload("res://demo/lookout_room.gd")
var w: Room
var time := 0.0
var stride := 0.0
var opening := 0.0
var sky := GradientTexture2D.new()
var water := GradientTexture2D.new()
var light := GradientTexture2D.new()


func _ready() -> void:
	for texture in [sky, water, light]:
		texture.gradient = Gradient.new()
		texture.fill_to = Vector2.DOWN
	sky.gradient.colors = PackedColorArray([Color("284963"), Color("719da0"), Color("c4bc97")])
	sky.gradient.offsets = PackedFloat32Array([0, 0.62, 1])
	water.gradient.colors = PackedColorArray([Color("79a5a0"), Color("296172"), Color("1c374d")])
	water.gradient.offsets = PackedFloat32Array([0, 0.5, 1])
	light.gradient.colors = PackedColorArray([Color("fffffff0"), Color("ffffff4c"), Color("ffffff00")])
	light.gradient.offsets = PackedFloat32Array([0, 0.4, 1])
	light.fill = GradientTexture2D.FILL_RADIAL
	light.fill_from = Vector2(0.5, 0.5)
	light.fill_to = Vector2(1, 0.5)
	light.width = 256
	light.height = 256


func _process(delta: float) -> void:
	time += delta
	if w.walking():
		stride += delta * 15.0
	opening = minf(1.0, opening + delta * 2.7) if w.opened else 0.0
	queue_redraw()


func box(x, y, width, height, c) -> void:
	draw_rect(Rect2(x, y, width, height), Color(c))


func line(x, y, u, v, c, width := 1.0) -> void:
	draw_line(Vector2(x, y), Vector2(u, v), Color(c), width, true)


func dot(x, y, radius, c) -> void:
	draw_circle(Vector2(x, y), radius, Color(c), true, -1, true)


func arc(x, y, radius, start, end, c, width := 1.0) -> void:
	draw_arc(Vector2(x, y), radius, start, end, 24, Color(c), width, true)


func shape(coords: Array, c) -> void:
	var points := PackedVector2Array()
	for i in range(0, coords.size(), 2):
		points.append(Vector2(coords[i], coords[i + 1]))
	draw_colored_polygon(points, Color(c))


func glow(x, y, width, height, c) -> void:
	draw_texture_rect(light, Rect2(x - width / 2, y - height / 2, width, height), false, Color(c))


func _pine(x: float, y: float, h: float, c: String) -> void:
	line(x, y, x, y - h, c, maxf(1, h * 0.018))
	for i in 5:
		var s := (0.044 + i * 0.022) * h
		var t := y - h + h * 0.14 * i
		shape([x, t, x + s, t + h * 0.32, x, t + h * 0.25, x - s, t + h * 0.35], c)


func _inlet() -> void:
	draw_texture_rect(sky, Rect2(0, 0, 1000, 151), false)
	glow(440, 108, 472, 218, "eed59e6b")
	shape([90,115,135,72,207,111,271,61,311,81,333,78,374,105,441,80,506,101,
		587,52,675,108,764,64,851,96,870,164,90,164], "597b88")
	shape([90,124,160,94,190,95,235,118,305,93,383,124,438,107,501,116,572,88,
		647,119,714,98,768,119,827,90,881,151,90,151], "456675")
	for i in 8:
		var x := 132 + fposmod(80 * i + time * 1.7, 610)
		glow(x, 96 + (i * 13) % 33, 286, 10 + i * 4, "d4e4cf44")
	for i in 49:
		var x := 128 + 15 * i
		var height := 14.0 + absf(sin(i * 6.83)) * 13.0 + cos(i * 0.39) * 12.0
		_pine(x, 149, height, "355364")
	shape([93,141,166,132,292,147,372,141,481,144,605,137,713,147,850,125,858,158,92,158],"2e4a58")
	draw_texture_rect(water, Rect2(0, 148, 1000, 78), false)
	for i in 110:
		var y := 149 + (i * 73) % 68
		var x := 119 + fposmod(79 * i + time * (7 + i % 4), 710)
		box(x, y, 3 + (i * 13) % 26, 1, "baddd147" if i % 3 else "1a394952")
	for i in 5:
		var x := 373 + i * 25
		var y := 143 - 6 * (i % 2) - 3 * (i % 3)
		box(x, y, 20, 148 - y, "273f50")
		shape([x - 3,y,x + 8,y - 7,x + 21,y - 4,x + 24,y], "253444")
		for j in 3:
			box(x + 3 + j * 5, y + 1, 2, 3, "f8c57f")
		glow(x + 9, y + 2, 38, 18, "ffd38369")
		for j in 5:
			var dx := sin(j * 3.15 + time * 3.0 + i) * 3.0
			box(x + 5 + dx, 150 + 2 * j, 9 - j, 1, "ffcf807e")
	for tree in [[124,219,180],[157,214,119],[187,212,73],[786,217,87],[811,219,152],[832,219,125]]:
		_pine(tree[0], tree[1], tree[2], "1c3847")
	shape([114,173,176,186,244,212,329,220,117,226], "1b3342")
	shape([629,227,695,211,735,208,798,183,862,173,863,223], "152e3c")
	for i in 214:
		var y := fmod(i * 93.47 + time * (184 + i % 5 * 41), 211.0)
		var x := 117 + fposmod(67.31 * i - 0.26 * y, 730)
		var long := 5 + i % 12
		line(x, y, x - long * 0.26, y + long, "e2f2ec58" if i % 5 == 0 else "d9f1ed2d")
	for i in 27:
		var v := fposmod(time * 1.6 + i * 0.321, 1.0)
		var x := 235 + i * 20
		var y := 174 + i * 17 % 39
		line(x - v * 6, y, x + v * 6, y, Color(0.70,0.93,0.9,0.48 * (1.0 - v)))


func _timber() -> void:
	for j in 13:
		var y := j * 17
		for side in [0, 822]:
			var width := 128 if side == 0 else 179
			box(side,y,width,17,"261f28")
			box(side,y,width,15,["583636","623c35","4d3233","583435"][j % 4])
			box(side,y,width,1,"996448")
			for k in 3:
				box(side + 6 + 36*k, y + 3 + (j + k * 17) % 9, 24 + (j * 13) % 32, 1, "281f284a")
	for x in [112, 817, 967]:
		box(x, 0, 22, 226, "251e27")
		box(x + 3, 0, 13, 222, "57352e")
		box(x + 4, 0, 2, 218, "a16748")
		for y in [43, 172, 203]:
			box(x - 2, y, 25, 7, "33272c")
			dot(x + 9, y + 3, 1.5, "bf8458")
	for x in [132, 813]:
		var end: int = x + (56 if x == 132 else -56)
		line(x,76,end,20,"281f29",15)
		line(x,76,end,20,"664236",9)
		line(x,79,end,23,"c08b59",1.6)
	box(126,207,704,13,"291f26")
	box(126,207,704,3,"98704d")
	box(0,0,1000,26,"241d24")
	for i in 8:
		box(i * 129, 6, 127, 13, ["4f302c","573931","52342d"][i % 3])
		box(i * 129 + 8, 16, 54 + i * 6, 1, "34232a")
		dot(i * 129 + 11,12,2,"bb8256")
	box(0, 20, 1000, 2, "b87848")
	box(0, 26, 1000, 2, "231c26a8")
	box(846, 96, 112, 8, "281f26")
	box(842, 94, 120, 3, "b0764c")
	for x in [853, 939]:
		shape([x,102,x + 13,102,x,117], "322028")
	for i in 6:
		var h := 22 + (7 * i) % 16
		box(848 + 8 * i,94-h,7,h,["893b2c","26414a","bd7545","395d56"][i%4])
		box(848 + 8 * i,89,7,2,"e7b464")


func _floorboards() -> void:
	for i in 6:
		var y := 218 + i * 12
		box(0, y, 1000, 12, "271c24")
		box(0, y, 1000, 11, ["72503d","654237","754936","603b31","5c382f","49302f"][i])
		box(0, y, 1000, 1, "ba83525d")
		for j in 7:
			var x := j * 167 + (i % 3) * 47
			line(x,y,x + (x - 500) / 120.0,y+12,"2b2027",1.4)
			box(x + 13, y + 3 + j % 3, 41 + (i + j) * 6 % 61, 1, "2d222947")
			box(x + 7, y + 4, 3, 2, "30282b")
	shape([138,218,518,218,489,286,21,286], "97bfbc21")
	shape([579,218,814,218,905,286,618,286], "9fcec41b")
	glow(171,233,143,27,"f9a64948")
	glow(860,228,101,22,"ffc96327")
	for i in 18:
		var p := 126 + (i*101)%407
		box(p,220+(i*41)%42,7+(i*29)%26,1,"e9c48b38")
	shape([599,225,827,225,888,276,616,276], "3b2027")
	shape([605,227,824,227,878,272,620,272], "953e2f")
	for y in [233, 264]:
		line(611 + (y-232)*0.34,y,826 + (y-232)*1.25,y,"df9a56",2)
	for i in 9:
		var x := 625 + 26 * i
		shape([x,249,x+8,239,x+21,249,x+12,258],"d08046")
		shape([x+5,249,x+9,244,x+16,249,x+11,254],"74332f")
	for x in Room.STOPS:
		var chosen: bool = x == Room.STOPS[w.stop]
		shape([x-6,259,x,256,x+6,259,x,262],"ffdf88" if chosen else "c08f5c")
		if chosen:
			line(x-12,264,x+12,264,"ffce69",1.6)
	box(0,278,1000,8,"2a1d25")
	box(0,278,1000,2,"8e5a3f")


func _stove() -> void:
	box(46,0,25,152,"20202a")
	box(64,0,4,152,"785444")
	for y in [36,114]:
		box(43,y,31,7,"382a30")
		box(44,y,30,1,"c17a4d")
	box(5,229,115,7,"271e25")
	for x in [23,94]:
		box(x,213,9,18,"191c27")
	box(15,147,93,72,"1c1d26")
	box(11,142,101,8,"3a2c30")
	box(12,142,99,2,"b2764c")
	box(18,215,87,2,"8e5440")
	box(26,158,67,48,"77473a")
	box(29,161,61,42,"341e27")
	for i in 8:
		var x := 30 + i * 7
		var h := 16 + 8 * sin(time * 5.7 + i * 1.9) + 4 * cos(time * 9 + i)
		shape([x,202,x + 2,196 - h * 0.62,x + 6,195 - h,x + 12,202],"e35829")
		shape([x,202,x + 6,202 - h * 0.75,x + 10,202],"ffc556")
	for x in [37,52,67,82]:
		line(x,161,x,204,"392329",3)
	dot(100,183,3,"d79551")
	glow(60,194,193 + sin(time * 4) * 5,132,"ff7a2f76")
	glow(62,239,247,60,"f7833156")
	arc(87,123,11,PI,TAU,"321f28",3)
	shape([73,122,100,122,105,140,70,140],"ab5b37")
	shape([75,126,61,117,65,127,75,133],"ba653b")
	box(73,121,28,3,"e79954")
	box(84,118,6,3,"392629")
	line(98,125,100,138,"f2b465",2)
	for i in 13:
		var p := fmod(time * 0.49 + i / 13.0, 1.0)
		var x := 62 + sin(p * 8 + time) * (1 + p * 7)
		dot(x,115 - p * 48,2 + p * 5,Color(0.98,0.94,0.82,0.23 * (1-p)))


func _lantern(x: int, length: int) -> void:
	draw_set_transform(Vector2(x, 22), sin(time * 1.6 + x) * 0.026)
	line(0,0,0,length,"2b2027",2)
	arc(0,length,5,PI,TAU,"c38c57",2)
	glow(0,length+21,177,159,"ff8e3396")
	shape([-13,length+3,13,length+3,18,length+18,12,length+40,-12,length+40,-18,length+18],"ae472d")
	shape([-11,length+5,11,length+5,15,length+18,10,length+37,-10,length+37,-15,length+18],"ff9c3b")
	shape([-4,length+4,4,length+4,7,length+20,4,length+37,-4,length+37,-7,length+20],"ffe795")
	for i in 5:
		line(-13,length+9+i*6,13,length+9+i*6,"993c254d")
	for y in [length, length+38]:
		box(-13,y,26,5,"47262a")
		box(-11,y+1,22,1,"c58147")
	line(0,length+43,0,length+58,"cf5534",3)
	dot(0,length+46,3,"ffc162")
	glow(0,length+20,79,86,"ffd15778")
	draw_set_transform(Vector2.ZERO)


func _wind_chime() -> void:
	var x := Room.CHIME.x
	var sway := 0.06 * sin(time * 2.8) + 0.16 * w.pulse_time * sin(w.pulse_time * 14.0)
	line(x,21,x,53,"432c2b",1.5)
	shape([x,50,x+10,58,x+12,69,x-12,69,x-9,58],"183747")
	shape([x-1,53,x+7,58,x+9,66,x-5,66,x-4,56],"568d89")
	line(x+5,57,x+8,64,"bedac0",2)
	box(x-13,68,26,3,"d3a159")
	draw_set_transform(Room.CHIME, sway)
	line(0,0,0,18,"452732",1.3)
	dot(0,4,3.2,"ffcf79")
	shape([-4,14,5,14,4,40,-5,38],"a03d35")
	line(1,19,0,29,"f6c893",1.6)
	draw_set_transform(Vector2.ZERO)
	if w.pulse_time > 0.0:
		for i in 2:
			var r := fmod(1.5 - w.pulse_time + i * 0.75, 1.5) / 1.5
			var tint := Color(1, 0.9, 0.62, (1 - r) * w.pulse_time * 0.75)
			arc(x,66,16 + 27 * r,-0.63,0.63,tint,1.6)
			arc(x,66,16 + 27 * r,PI-0.63,PI+0.63,tint,1.6)


func _screen() -> void:
	# The painted blind and the collision rectangle share their transform.
	var left := Room.CLOSED.x - Room.PANEL.x / 2
	line(left - 8,22,left - 8,201,"30212c",2)
	line(left - 7,22,left - 7,201,"d6a25c",1)
	var end := 49 + (Room.CLOSED.y - w.screen.position.y) * 0.61
	box(left-12,end,9,26,"58302a")
	box(left-11,end+2,7,16,"cf843b")
	dot(left-8,end+23,2,"eab96e")
	draw_set_transform(w.screen.position)
	box(-39,-102,78,204,"2b2026")
	box(-36,-102,72,197,"b88653")
	box(-30,-97,60,188,"dab87c")
	dot(6,-23,21,"b75433")
	for i in 3:
		var x := -24 + i * 9
		var h := 77 + i * 21
		line(x,81,x+10,81-h,"5a5239",2.5)
		for j in 3:
			var y := 77 - h + j * 24
			var sign_x := 1 if (j+i) % 2 else -1
			shape([x+8,y,x+8+sign_x*9,y-11,x+8+sign_x*16,y-14,x+8+sign_x*10,y-5],"565337")
			line(x+3,y+14,x+8,y+15,"524b34",1.5)
	for i in 30:
		box(-33,-100+6*i,66,1,"572f2936")
	for x in [-34,30]:
		box(x,-101,5,201,"75452e")
		box(x+1,-98,1,197,"f2bc68")
	for y in [-97,-70,60,86]:
		box(-38,y,76,6,"6b392d")
		box(-37,y,74,1,"e5a45a")
	box(-40,94,80,8,"38252a")
	box(-37,95,74,2,"a26639")
	for x in [-30,30]:
		dot(x,98,2,"e6ad60")
	draw_set_transform(Vector2.ZERO)
	box(left-7,5,92,26,"2d2026")
	box(left-4,7,86,19,"804731")
	box(left-4,9,86,3,"d8924f")
	for x in [left+2,left+70]:
		box(x,5,7,25,"442530")
		dot(x+3,17,2,"f2c073")
	arc(left-8,21,8,0,TAU,"814b33",4)
	dot(left-8,21,2,"f2c26f")


func _lock(x: float, y: float) -> void:
	arc(x,y,5,PI,TAU,"2c1b28",4)
	arc(x,y,5,PI,TAU,"f7c371",2)
	box(x-7,y-1,14,12,"39232a")
	box(x-6,y,12,10,"efb652")
	dot(x,y+4,1.9,"4e2825")
	box(x-1,y+5,2,3,"4e2825")


func _satchel() -> void:
	for x in [834,941]:
		box(x,202,10,32,"34222b")
	box(826,201,135,10,"41292b")
	box(826,200,135,4,"ac6843")
	arc(871,161,14,PI,TAU,"211c29",7)
	arc(871,161,14,PI,TAU,"915337",4)
	shape([843,158,896,158,905,197,838,197],"182533")
	shape([843,169,897,167,900,195,841,195],"275477")
	shape([842,158,896,158,900,174,892,180,848,180,840,174],"497e99")
	line(843,160,895,160,"a4bcb4",2)
	line(842,175,851,178,"7eabb7")
	for x in [849,887]:
		box(x,158,6,37,"6d3d2a")
		box(x,176,6,6,"db9d53")
	_lock(871,174)
	for i in 2:
		var x := 911 + i*17
		box(x,167-i*4,14,31+i*4,"2c2530")
		box(x,166-i*4,15,6,"bb6c3e")
		box(x-5,190,19,9,"38242d")
		box(x-4,197,18,2,"9e6140")


func _rib(top: float, hem: float, radius: float, side: float, spread: float) -> PackedVector2Array:
	var points := PackedVector2Array()
	for i in 11:
		var p := i / 10.0
		var curve := lerpf(pow(p, 0.64), sqrt(1.0 - pow(1.0-p, 2.5)), spread)
		var y := lerpf(top, hem + 3.0 * cos(side * PI), p)
		points.append(Vector2(Room.RACK.x + radius * side * curve, y))
	return points


func _umbrella() -> void:
	var x := Room.RACK.x
	glow(x,237,148,34,"1f1526c4")
	box(x-33,228,66,9,"2a2028")
	box(x-29,227,58,4,"bc7440")
	box(x-19,217,38,11,"55322c")
	box(x-11,198,22,23,"33232a")
	box(x-10,207,20,5,"cc8f45")
	line(x,105,x,210,"392330",6)
	line(x+1,141,x+1,206,"df9855",2)
	# The spring clamp releases only once the ledger verifies the host effect.
	var t := ease(opening, 0.45)
	var spread := t + 0.06 * sin(PI * t)
	var top := 105 - 25 * spread
	var hem := 182 - 46 * spread
	var radius := 18 + 72 * spread
	if opening > 0.0:
		for i in [-1,1]:
			line(x,169,x + i*radius*0.66,hem-9,"512433",3)
			line(x,168,x + i*radius*0.66,hem-10,"f0bb68",1.5)
	var colors := ["982927","c6382e","e24f36","f66a42","d7372b","ad2d29"]
	var trim := "ffe28d" if w.alternate else "f6a85d"
	line(x,top-12,x,top+8,"40222b",5)
	dot(x,top-10,2.4,trim)
	var left := _rib(top,hem,radius,-1,spread)
	for i in 6:
		var right := _rib(top,hem,radius,(i-2)/3.0,spread)
		var edge := PackedVector2Array()
		for j in 7:
			var p := j / 6.0
			edge.append(left[-1].lerp(right[-1],p) + Vector2.UP * sin(p*PI) * (1.6+spread*4))
		var silk := left.duplicate()
		silk.append_array(edge.slice(1,-1))
		for j in range(right.size()-1,0,-1):
			silk.append(right[j])
		draw_colored_polygon(silk,Color(colors[i]))
		draw_polyline(left,Color("ffbc70a8"),1.25,true)
		draw_polyline(edge,Color(trim),1.8,true)
		draw_circle(left[-1],1.8,Color("ffd083"),true,-1,true)
		if w.alternate:
			draw_line(left[8],right[8],Color(trim),3,true)
		left = right
	draw_polyline(left,Color("ffc87fa6"),1.2,true)
	draw_circle(left[-1],1.8,Color(trim),true,-1,true)
	box(x-4,top-2,8,4,"992f27")
	box(x-3,top-2,6,1.6,trim)
	if opening <= 0.0:
		box(x-15,145,30,8,"72232a")
		box(x-15,146,30,5,trim)
		line(x+11,149,x+22,162,trim,2.4)
		dot(x+22,163,3,trim)
	if not w.permitted:
		_lock(x,144)
	elif not w.ticket.is_empty():
		glow(x,93,67,51,"ffce587a")
		var y := 80 + sin(time * 4.3) * 2
		shape([x-8,y,x,y+8,x+8,y,x,y+3],"ffebb1")
		if w.ticket.state == "running":
			var fraction: float = 1.0 - float(w.ticket.due - w.tick) / Room.DELAY
			arc(x,150,39,-PI/2,-PI/2+TAU*fraction,"ffe89a",2.8)


func _sight() -> void:
	if w.cone.size() < 3:
		return
	var seen: bool = w.frame.get("next") == "preview"
	draw_colored_polygon(w.cone, Color("ffe19425" if seen else "b5ece422"))
	var tip: Vector2 = w.cone[0]
	for i in [1, w.cone.size() - 1]:
		draw_line(tip,w.cone[i],Color("ffe69785" if seen else "c2eee578"),1.1,true)
	var end: Vector2 = w.cone[17]
	if seen:
		end = Room.RACK
		glow(end.x,end.y,168,170,"ffcc5d38")
	draw_dashed_line(tip,end,Color("fff4c7bb" if seen else "d3f4ed77"),1.2,5.0)
	if seen:
		for i in [-1,1]:
			for j in [-1,1]:
				var x: float = end.x + i*29
				var y: float = end.y + j*45
				line(x,y,x-i*9,y,"ffe698",2)
				line(x,y,x,y-j*9,"ffe698",2)


func _mei() -> void:
	var foot := sin(stride) if w.walking() else 0.0
	var rise := 3 * absf(foot) + sin(time * 2.8) * 0.65
	var pointing: bool = w.ticket.get("state") == "running"
	glow(w.actor_x,244,108,23,"271722df")
	draw_set_transform(Vector2(w.actor_x,242), 0, Vector2(w.facing,1))
	for i in [-1,1]:
		var x: float = i * (9 + foot * 11)
		var y := -4 - maxf(0.0, i * cos(stride) * 6.0) if w.walking() else -4.0
		line(i * 7,-35,x,y-4,"232134",11)
		line(x-4,y,x+10,y,"34202a",9)
		line(x-5,y+3,x+11,y+3,"cb7845",2)
		line(x-5,y-11,x+5,y-11,"9d5b39",3)
	var y := -62.0 - rise
	shape([-13,y-10,12,y-8,23,-26,-25,-26],"182733")
	shape([-13,y-6,10,y-5,20,-30,-21,-30],"266460")
	shape([4,y-7,11,y-5,20,-30,10,-30],"499887")
	line(7,y-2,11,-31,"77bd9c",1.8)
	line(-17,-34,17,-34,"e7a448",2)
	for i in 3:
		dot(3+i,y+1+i*9,1.25,"f8ba65")
	line(-16,-29,17,-29,"459482",1.5)
	line(-10,y,-18-foot*8,-40,"19404b",12)
	dot(-18-foot*8,-38,5,"cd7950")
	dot(-6,y-27,24,"241f2d")
	dot(-24,y-35,11,"231d2b")
	arc(-23,y-35,8,PI,5.5,"6e4841",2)
	line(-25,y-43,-16,y-39,"d57239",3)
	dot(3,y-24,18,"ce7752")
	dot(6,y-27,16,"f9b779")
	shape([-18,y-36,-5,y-51,14,y-44,23,y-37,17,y-36,19,y-32,3,y-37,-4,y-24,-15,y-17],"2c202d")
	line(-13,y-40,-2,y-45,"70483d",2)
	line(-5,y-45,10,y-43,"6f443b",2)
	dot(-5,y-22,4.8,"e38d62")
	dot(-6,y-18,1.8,"ffcb65")
	if fmod(time,3.9) < 3.76:
		dot(15,y-29,2.4,"2d202c")
		dot(15.6,y-29.7,0.7,"fff2cf")
	else:
		line(12,y-29,18,y-29,"352132",2)
	line(11,y-34,16,y-35,"542d2b",1.6)
	line(9,y-23,13,y-23,"ec8562",2)
	line(11,y-17,16,y-18,"9b473a",1.6)
	var sway := sin(time*3.9)*3
	shape([-9,y-9,-34,y+4+sway,-28,y+11+sway,-5,y-6],"bd402a")
	line(-25,y+1+sway,-29,y+5+sway,"f58939",1.5)
	line(-15,y-10,14,y-9,"ae3926",11)
	line(-15,y-12,14,y-11,"ff963b",4)
	var hand_x := 34.0 if pointing else 19.0+6*foot
	var hand_y := y-9 if pointing else -39.0-rise
	line(7,y,hand_x-1,hand_y-2,"205250",13)
	line(7,y-3,hand_x-2,hand_y-4,"42947d",7)
	dot(hand_x,hand_y,5.7,"f5ab68")
	if pointing:
		line(hand_x,hand_y-1,hand_x+8,hand_y-3,"ffc076",3)
	draw_set_transform(Vector2.ZERO)


func _draw() -> void:
	_inlet()
	_timber()
	_floorboards()
	_stove()
	_satchel()
	_wind_chime()
	_lantern(175,40)
	_lantern(931,16)
	_sight()
	_screen()
	_umbrella()
	_mei()
