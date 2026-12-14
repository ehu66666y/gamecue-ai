extends "res://glasshouse/paint.gd"
## Fixed illustration. A seeded brush keeps restaging the same plants inexpensive.

var brush := RandomNumberGenerator.new()


func _draw() -> void:
	brush.seed = 34791
	_sky()
	_ironwork()
	_rails()
	_benches()
	_tree(548, 0)
	_tree(719, 1)
	_bouquet(372, 410, 1.1)
	_bouquet(802, 433, 0.71)
	_hanging(-3, 75, 1)
	_hanging(1278, 78, -1)
	_lamp(364, 164)
	_lamp(789, 164)
	_foliage(12, 454, 1)
	_foliage(1268, 454, -1)
	# Warm light crosses the glass, brick and timber together.
	shape([117,71, 318,71, 690,454, 436,454], "ffedab22")
	shape([661,71, 732,71, 1043,454, 925,454], "fff2c01c")
	for i in 310:
		var x := brush.randf_range(30, 1250)
		var y := brush.randf_range(85, 442)
		line(x, y, x+brush.randf_range(1, 4), y-0.9, 1, "fff3c75c")


func _sky() -> void:
	for y in range(70, 406, 3):
		var shade := Color("b8dcd3").lerp(Color("ffe4a4"), (y - 70.0) / 308.0)
		draw_rect(Rect2(0, y, 1280, 3), shade)
	for r in [156, 121, 94, 68]:
		oval(464, 196, r, r, "fff3b639")
	oval(464, 196, 53, 53, "fff8cd")
	for center in [Vector2(183,190), Vector2(754,168), Vector2(1160,232)]:
		for i in 6:
			oval(center.x + i*28.0, center.y - sin(i * 0.67)*14, 44, 11 + i, "fff9d67a")
	shape([0,235,132,263,249,226,338,251,466,219,554,242,675,200,774,245,901,202,
		1036,238,1132,212,1280,247,1280,390,0,390], "8ebbac8e")
	for layer in 2:
		for x in range(-24, 1329, 28):
			var floor_y := 302.0 + layer*42 + sin(x*0.019)*22
			var h := brush.randf_range(32, 100)
			var tone := "8ab399" if layer == 0 else "6f9e83"
			if brush.randf() < 0.52:
				shape([x-24,floor_y, x-16,floor_y-h*0.63, x,floor_y-h,
					x+13,floor_y-h*0.55, x+21,floor_y], tone+"99")
			else:
				oval(x, floor_y-0.3*h, 33, h*0.52, tone+"aa")
			line(x, floor_y-h*0.53, x, floor_y+19, 2, "eff1b840")
			block(x-14, floor_y, 32, 116, tone+"99")


func _ironwork() -> void:
	for x in range(-155, 1281, 212):
		shape([x+8,75,x+53,75,x+196,299,x+184,299], "ffffff24")
		line(x+115, 92, x+205, 209, 1.4, "fffce86c")
		line(x+119, 91, x+178, 168, 4.0, "fffce859")
		line(x, 69, x, 359, 12, "397065")
		line(x-2, 69, x-2, 359, 4, "7eab8c")
		line(x+5, 69, x+5, 359, 2, "244f4b")
	for y in [204, 342]:
		block(0, y, 1280, 7, "5a8871")
		block(0, y, 1280, 2, "b3c998")
		line(0, y+7, 1280, y+7, 1, "375948")
	for x in [57, 481, 905, 1329]:
		curve([x, 262, x, 158, x+58, 107, x+207, 81], "29584e", 11)
		curve([x, 262, x, 158, x+58, 107, x+207, 81], "658d70", 4)
		curve([x, 262, x, 158, x-58, 107, x-207, 81], "29584e", 11)
		curve([x, 262, x, 158, x-58, 107, x-207, 81], "658d70", 4)
		line(x, 75, x, 354, 16, "244c45")
		line(x-2, 75, x-2, 354, 6, "4e8367")
		for y in [195, 262, 324]:
			block(x-12, y, 24, 9, "29574c")
			block(x-12, y, 24, 2, "8aad7c")
			oval(x, y+4, 2.7, 2.7, "ceb67b")
	block(0, 68, 1280, 21, "123b34")
	block(0, 74, 1280, 6, "3a6250")
	line(0, 88, 1280, 88, 2, "a9ae75")
	block(0, 89, 1280, 8, "29423532")


func _rails() -> void:
	for x in [266, 1014]:
		shape([x-28,78,x+28,78,x+9,119,x-9,119], "425949", "243e35")
		oval(x, 119, 21, 21, "233e36")
		oval(x, 119, 17, 17, "bc8454")
		oval(x, 119, 12, 12, "745136")
		oval(x, 119, 6, 6, "e3bd7b")
		line(x, 140, x, 385, 3, "735439")
		line(x+2, 140, x+2, 385, 2, "e6b877")
	line(266, 103, 1014, 103, 4, "324638")
	line(266, 104, 1014, 104, 1.8, "eac180")
	line(266, 132, 1014, 132, 4, "4d4a31")
	line(266, 131, 1014, 131, 1.8, "edd098")
	for x in range(290, 999, 13):
		line(x, 130, x+3, 134, 1.3, "745139")


func _benches() -> void:
	block(0, 350, 1280, 111, "6e8263")
	for y in [366, 397, 433]:
		block(0, y, 1280, 3, "4e644e")
		block(0, y+3, 1280, 2, "b5a474")
	for x in range(-60, 1370, 98):
		line(x,350, x*1.31-180,455, 2, "405d47")
		line(x+3,350, x*1.31-177,455, 1.4, "a7a271")
	oval(616, 437, 349, 17, "273e357c")
	for x in [425, 598, 743]:
		block(x, 395, 28, 56, "67472c")
		block(x, 397, 17, 50, "a26642")
		line(x+3,403,x+3,445,2,"ce9452")
	block(416, 410, 370, 19, "945534")
	block(416, 413, 370, 3, "c58548")
	shape([389,397,412,361,779,361,808,397], "cd945c", "6b482e")
	block(389,397,419,16,"7a472b")
	block(389,397,419,9,"a5633d")
	line(389,397,808,397,3,"f3bd70")
	for x in [403,460,737,794]:
		oval(x, 405, 3, 3, "53382a")
		oval(x-1, 404, 1.1, 1.1, "f4c37b")


func _pot(x: float, y: float, width: float, height: float, glaze: String) -> void:
	var w := width
	var h := height
	oval(x+5,y+2,w*0.98,7,"31291e7a")
	shape([x-w,y-h,x+w,y-h,x+w*0.72,y,x-w*0.72,y], "703f2e","593b28")
	shape([x-w,y-h,x+w*0.74,y-h,x+w*0.44,y-2,x-w*0.68,y-2],glaze)
	line(x-w*0.77,y-h*0.72,x-w*0.6,y-7,w*0.09,"ffd27a66")
	block(x-w-3,y-h-3,2*w+6,13,"743d2b")
	block(x-w-2,y-h-2,2*w+4,8,"d68a4a")
	block(x-w-2,y-h-2,2*w+4,2,"f5bd70")
	line(x-w*0.8,y-h*0.46,x+w*0.78,y-h*0.46,2,"f1bc6c")
	for i in range(-2, 3):
		var u := x+i*w*0.28
		shape([u-4,y-h*0.46,u,y-h*0.46-4,u+4,y-h*0.46,u,y-h*0.46+4],"f8d089")


func _tree(x: float, index: int) -> void:
	_pot(x, 387, 57, 56, "bf6637" if index == 0 else "b85b36")
	line(x, 332, x-4, 217, 11, "604226")
	line(x-1, 330, x-5, 219, 4, "bea159")
	for branch in [-1.0, 1.0]:
		line(x,302,x+branch*51,251,7,"62472b")
		line(x,300,x+branch*51,249,2,"b89a55")
		line(x,319,x+branch*65,289,5,"745333")
	oval(x, 275, 73, 60, "28583d")
	oval(x-26, 260, 49, 51, "487a43")
	oval(x+23, 244, 50, 53, "447340")
	var greens := [["8bab49","537e40"],["528642","36663d"],["77974a","396e36"],
		["658f43","37613c"],["4b824e","295645"]]
	for i in 50:
		var angle := i * 2.4
		var span := brush.randf_range(49,94)
		var direction := Vector2.from_angle(angle)
		var origin := Vector2(x,265) + direction * span * 0.39
		var tip := Vector2(x,260) + direction * Vector2(span,span*0.89)
		var hue: Array = greens[(i+index*2)%greens.size()]
		leaf(origin, tip, brush.randf_range(9,16), hue[0], hue[1])
	for offset in [Vector2(-46, -26),Vector2(29,-49),Vector2(-55,32),Vector2(58,9),Vector2(9,-30)]:
		flower(Vector2(x,266) + offset, 6.6, "fff4cf")
	curve([x-6,218,x+8,229,x-6,241,x,260],"75472c",3)


func _bouquet(x: float, y: float, s: float) -> void:
	_pot(x, y, 31*s, 44*s, "bc633c")
	for i in 16:
		var u := x+brush.randf_range(-47,47)*s
		var v := y-brush.randf_range(62,117)*s
		leaf(Vector2(x,y-46*s),Vector2(u,v), 9*s, "91a65c","4a743e")
		if i%2 == 0:
			flower(Vector2(u,v),brush.randf_range(5,10)*s,"f8c35b" if i%4 == 0 else "e97344")


func _hanging(x: float, y: float, facing: int) -> void:
	for i in 7:
		var u := x + facing*(8+i*25)
		var h := brush.randf_range(55,172) - i*3
		var bend := brush.randf_range(-24,24)
		var a := Vector2(u,y)
		var b := Vector2(u+22,y+29)
		var c := Vector2(u-22,y+h*0.83)
		var d := Vector2(u+bend,y+h)
		curve([a.x,a.y,b.x,b.y,c.x,c.y,d.x,d.y],"315d43",3)
		var count := int(h/21)+1
		for j in count:
			var s := 1 if (j+i)%2 == 0 else -1
			var root := a.bezier_interpolate(b,c,d,(j+0.4)/count)
			var tip := root + Vector2(s*brush.randf_range(13,34),brush.randf_range(12,39))
			leaf(root,tip,brush.randf_range(8,14),"497f51" if i%2 else "73964b", "245641")
		if i == 1 or i == 5:
			flower(d, 9, "efaa5d")


func _foliage(x: float, y: float, facing: int) -> void:
	for i in 26:
		var u := x+brush.randf_range(-43,152)*facing
		var v := y-brush.randf_range(31,190)
		var t := Vector2(x+brush.randf_range(0,98)*facing,y)
		var end := Vector2(u,v)
		var pair: Array = [["527d45","295844"],["366949","194d42"],["6a904c","2f613d"]][i%3]
		leaf(t, end, brush.randf_range(13,26), pair[0], pair[1])
		if i%4 == 0:
			flower(end, 11, "f3b864" if i%8 else "d36948")


func _lamp(x: float, y: float) -> void:
	line(x,84,x,y,2,"36554b")
	oval(x,y+17,48,48,"fff3bd36")
	oval(x,y+14,12,16,"ffeda2")
	oval(x-3,y+10,6,10,"fffadc")
	shape([x-27,y+12,x-9,y-4,x-8,y-13,x+8,y-13,x+9,y-4,x+27,y+12],
		"387268","22493b")
	line(x-27,y+12,x+27,y+12,4,"bc8652")
	line(x-10,y-2,x-20,y+8,3,"79a886")
