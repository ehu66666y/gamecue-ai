extends Control
## Cut-paper harbour. All dimensions are in the 1000 x 600 design viewport.
const DEEP := Color("103832")
const PAPER := Color("fff9ea")
const ORANGE := Color("ffae63")
const HAIR := Color("142f31")
const SKIN := Color("ffc99d")
const SHADE := Color("d8855c")
const COAT := Color("256963")
const SEA := Color("497d79")


func _box(x: float, y: float, w: float, h: float, c: Color) -> void:
	draw_rect(Rect2(x, y, w, h), c)


func _line(x: float, y: float, u: float, v: float, c: Color, width := 2.0) -> void:
	draw_line(Vector2(x, y), Vector2(u, v), c, width, true)


func _dot(x: float, y: float, r: float, c: Color) -> void:
	draw_circle(Vector2(x, y), r, c, true, -1, true)


func _points(coords: Array) -> PackedVector2Array:
	var points := PackedVector2Array()
	for i in range(0, coords.size(), 2):
		points.append(Vector2(coords[i], coords[i + 1]))
	return points


func _poly(coords: Array, c: Color) -> void:
	draw_colored_polygon(_points(coords), c)


func _stroke(coords: Array, c: Color, width := 2.0) -> void:
	draw_polyline(_points(coords), c, width, true)


func _rope(a: Vector2, b: Vector2, drop: float, c: Color, width := 2.0) -> void:
	var points := PackedVector2Array()
	for i in 21:
		var t := i / 20.0
		points.append(a.lerp(b, t) + Vector2(0, drop * 4 * t * (1 - t)))
	draw_polyline(points, c, width, true)


func _oval(x: float, y: float, rx: float, ry: float, c: Color) -> void:
	var points := PackedVector2Array()
	for i in 28:
		points.append(Vector2(x + cos(i * TAU / 28) * rx, y + sin(i * TAU / 28) * ry))
	draw_colored_polygon(points, c)


func _horizon(t: float) -> void:
	_box(0, 64, 634, 384, Color("b6d1bd"))
	for i in 24:
		_box(0, 64 + i * 8, 634, 8, Color("75a39e").lerp(Color("ffe3b8"), i / 23.0))
	_dot(234, 164, 47, Color("ffedb1"))
	_box(154, 150, 98, 4, Color("d2dabe"))
	_box(211, 181, 116, 5, Color("e9dcac"))
	_poly([0,198, 46,169, 100,180, 152,192, 187,213, 243,193, 301,205,
		365,146, 433,163, 509,135, 634,178, 634,279, 0,279], Color("82a79a"))
	_poly([0,222, 81,199, 139,207, 222,243, 282,224, 320,217, 400,181,
		467,220, 542,184, 634,196, 634,278, 0,278], Color("59877e"))
	for i in 25:
		var x := (i * 67) % 633
		var h := 14 + (i * 31) % 30
		_box(x, 270 - h, 30, h, Color("47746c"))
		_poly([x-3,270-h, x+15,261-h, x+33,270-h], Color("406961"))
		for j in 3:
			_box(x + j * 8 + 4, 276 - h, 4, 5, Color("e7be76") if (i+j)%4 else SEA)
	# Lighthouse and rail
	draw_set_transform(Vector2(-90, 0))
	_poly([263,258, 273,178, 285,178, 296,258], Color("f3ddaf"))
	_poly([281,178, 285,178, 296,258, 285,258], Color("b3b496"))
	_poly([271,199, 288,201, 290,214, 269,212], Color("ce6039"))
	_poly([267,229, 292,232, 294,246, 265,242], Color("ce6039"))
	_box(266, 181, 26, 5, DEEP)
	_box(270, 165, 18, 16, DEEP)
	_box(273, 167, 12, 12, Color("ffcd65"))
	_dot(279, 173, 3 + sin(t * 2.5), PAPER)
	_poly([265,165, 279,155, 293,165], Color("963f2d"))
	_line(279, 156, 279, 148, DEEP)
	_poly([254,260, 262,248, 310,244, 348,263, 365,275, 224,275], Color("2d5c54"))
	draw_set_transform(Vector2.ZERO)
	_box(0, 264, 634, 111, SEA)
	for i in 125:
		var x := fposmod(i * 91.1 + sin(t + i) * 5, 622.0)
		var y := 266 + i * 59 % 97
		_box(x, y, 4 + i % 23, 1 + i % 2, Color("a6d2bc75") if i%4 else Color("203e3d66"))
	for i in 24:
		var x := 228 + sin(i * 2.3 + t * 1.6) * (i + 1)
		_box(x, 265 + i * 3, 3 + (i * 13) % 34, 2, Color("ffd88a95"))
	# A tug at its mooring, rising slightly in the swell.
	var up := sin(t * 1.7) * 1.8
	draw_set_transform(Vector2(0, up))
	_box(125, 220, 3, 69, DEEP)
	_stroke([81,263, 126,223, 190,277], DEEP, 1)
	_poly([127,222, 147,224, 126,232], Color("ed7946"))
	_box(91, 250, 49, 32, Color("d8c292"))
	_box(85, 247, 61, 5, DEEP)
	for i in 3:
		_box(95 + i * 14, 254, 11, 10, Color("ffcd77"))
	_box(62, 260, 12, 19, DEEP)
	_poly([31,269, 121,276, 195,266, 183,291, 50,291], Color("243f3c"))
	_poly([39,279, 161,282, 190,276, 186,284, 43,286], Color("b54e31"))
	for x in [53, 69, 85, 154, 170]:
		_dot(x, 278, 3, PAPER)
	draw_set_transform(Vector2.ZERO)


func _pier() -> void:
	# Pier boards, reflected sky and a mooring rope.
	_box(0, 354, 634, 95, Color("916951"))
	for i in 6:
		_box(0, 354 + i * 16, 634, 13, Color("af8969").darkened(0.065 * i))
		_line(0, 366 + i * 16, 634, 366 + i * 16, Color("594532"), 1)
		for j in 4:
			var seam := 72 + i * 43 % 80 + j * 156
			_line(seam, 354+i*16, seam-7, 366+i*16, Color("604936"), 1)
			_dot(seam+6, 360+i*16, 1.5, DEEP)
	for i in 33:
		_box(i*223 % 618, 359 + i*57 % 88, 5 + i*19 % 64, 2, Color("cee7d555"))
	_rope(Vector2(14,301), Vector2(325,315), 35, Color("3b4a3f"), 6)
	_rope(Vector2(325,315), Vector2(606,301), 34, Color("3b4a3f"), 6)
	for x in [14, 325, 606]:
		var y := 299 if x != 325 else 312
		_box(x-11, y-9, 22, 371-y, Color("3c4a3e"))
		_box(x-8, y-5, 5, 359-y, Color("886d4d"))
		_oval(x, y-9, 11, 4, Color("bb9061"))
		for j in 3:
			_line(x-13, y+j*4, x+12, y+j*4+2, Color("cab37d"), 3)
	# Hanging lamp and rigging frame the sky.
	_box(4, 64, 14, 221, DEEP)
	_line(10, 147, 95, 67, DEEP, 7)
	_rope(Vector2(8,74), Vector2(370,48), 40, DEEP, 3)
	_rope(Vector2(11,93), Vector2(338,37), 43, DEEP, 1.5)
	for i in 5:
		var x := 107 + i * 34
		var a := (x - 8) / 362.0
		var y := 74 - 26 * a + 160 * a * (1 - a)
		_poly([x,y, x+19,y+1, x+8,y+16], Color("a84d32") if i % 2 else Color("f9d291"))
	_line(54, 82, 54, 145, DEEP, 3)
	_dot(54, 157, 32, Color("ffbd5440"))
	_oval(54, 157, 16, 23, Color("e76536"))
	_oval(54, 157, 11, 20, Color("ffa741"))
	_oval(54, 157, 5, 16, Color("ffe58c"))
	_box(43, 135, 22, 5, DEEP)
	_box(43, 175, 22, 5, DEEP)
	_line(54, 181, 54, 194, Color("ac4d31"), 4)


func _crate(x: float, y: float, w: float, h: float) -> void:
	_box(x, y, w, h, Color("663c2d"))
	_box(x+3, y+3, w-6, h-6, Color("be7442"))
	for i in [1, 2]:
		_line(x+3, y+i*h/3, x+w-3, y+i*h/3, Color("925233"))
	_line(x+5, y+h-6, x+w-6, y+6, Color("e6a763"), 6)
	for side in [x+6, x+w-13]:
		_box(side, y, 7, h, Color("9a5435"))
		_dot(side+3, y+6, 1.5, DEEP)
		_dot(side+3, y+h-6, 1.5, DEEP)


func _visitor(t: float, sample_id: int) -> void:
	var lean := 0.0 if sample_id == 1 else 6.0 + 2.0 * sin(t * 2)
	_oval(137, 402, 60, 8, Color("14383185"))
	_poly([102,347, 155,349, 175,393, 153,397, 133,364, 118,398, 96,397], Color("283e45"))
	_oval(162, 399, 20, 6, HAIR)
	_oval(103, 399, 17, 6, HAIR)
	draw_set_transform(Vector2(lean, 1.2 * cos(t * 2)))
	_poly([112,276, 143,274, 156,291, 163,341, 172,358, 99,360, 90,344, 97,304], Color("284c55"))
	_poly([131,282, 151,285, 158,297, 163,351, 134,351], Color("416c78"))
	_poly([96,282, 78,295, 72,340, 109,348, 116,300], Color("764530"))
	_poly([86,292, 77,307, 82,332, 105,333, 110,296], Color("b15d36"))
	_box(84, 308, 22, 5, Color("dd9350"))
	_poly([109,271, 106,240, 122,226, 144,225, 161,240, 158,251, 165,258,
		159,261, 156,274, 140,276, 138,287, 115,281], SKIN)
	_poly([104,267, 96,243, 111,227, 144,229, 160,241, 141,242, 133,256,
		126,254, 124,263, 117,273], HAIR)
	_dot(130, 257, 5, SHADE)
	_dot(152, 251, 2.5, HAIR)
	_line(146, 244, 154, 245, HAIR)
	_line(155, 265, 159, 264, Color("ac5636"))
	_poly([96,241, 102,223, 117,214, 145,219, 158,231, 176,239, 136,235], Color("df994b"))
	_poly([91,236, 118,229, 146,229, 157,235, 94,247], Color("ffce71"))
	_poly([103,269, 145,276, 149,286, 111,288, 96,279], Color("df6737"))
	_poly([113,288, 145,281, 157,290, 139,298, 105,291], Color("f89755"))
	if sample_id != 1:
		_crate(144, 299, 73, 52)
		_stroke([114,304, 139,343, 180,350], Color("193d48"), 24)
		_stroke([114,301, 140,337, 180,345], Color("4d7581"), 17)
		_oval(184, 345, 10, 8, SKIN)
	else:
		_stroke([113,302, 109,326, 116,351], Color("57797d"), 19)
		_dot(117, 356, 8, SKIN)
	draw_set_transform(Vector2.ZERO)


func _umbrella(t: float, dip: float, y: float) -> void:
	draw_set_transform(Vector2(414, y), 0.15 - dip * 0.21 + sin(t * 1.3) * 0.012)
	_line(0, -225, 0, 18, HAIR, 6)
	_line(-1, -211, -1, 11, Color("d49b5e"), 2)
	draw_arc(Vector2(-10, 15), 10, 0, PI, 14, Color("5a3428"), 6, true)
	# Curved underside, radial ribs and alternating canvas panels.
	_oval(0, -138, 145, 18, Color("8a3b2c"))
	for x in [-130, -70, 65, 136]:
		_line(0, -114, x, -140, Color("643931"), 2)
	_poly([-153,-138, -128,-166, -93,-190, -49,-206, 0,-214, 55,-205,
		97,-190, 128,-167, 153,-138, 112,-143, 80,-136, 31,-147,
		0,-136, -49,-146, -83,-136, -118,-145], Color("c74a2b"))
	_poly([-153,-138, -128,-166, -93,-190, -49,-206, 0,-214, -51,-189,
		-74,-162, -83,-136, -118,-145], Color("ff9252"))
	_poly([-83,-136, -74,-162, -51,-189, 0,-214, 0,-136, -49,-146], Color("e96334"))
	_poly([0,-214, 51,-188, 74,-162, 80,-136, 31,-147, 0,-136], Color("fb7742"))
	_poly([0,-214, 55,-205, 97,-190, 128,-167, 153,-138, 113,-164, 81,-183], Color("e46739"))
	_stroke([-153,-138, -118,-145, -83,-136, -49,-146, 0,-136, 31,-147,
		80,-136, 112,-143, 153,-138], Color("ffbf71"), 3)
	for x in [-153, -83, 0, 80, 153]:
		_dot(x, -136, 3, Color("79362a"))
	_dot(0, -214, 6, Color("79362a"))
	_line(-138, -157, -94, -189, Color("ffc57d"), 3)
	draw_set_transform(Vector2.ZERO)


func _head(t: float, nod: float, glance: float, lift: float) -> void:
	# Rotate at the neck. A sideways glance shifts the face inside the hair silhouette.
	draw_set_transform(Vector2(465, 274 + lift + nod * 7), -0.22 * nod - 0.07 * glance)
	_oval(30, -40, 29, 41, HAIR)
	_dot(51, -58, 22, HAIR)
	_dot(59, -47, 13, Color("20433f"))
	_stroke([48,-78, 38,-70, 36,-55], ORANGE, 4)
	_poly([-25,-76, -36,-58, -36,-43, -42,-32, -36,-29, -33,-17, -22,-9,
		-10,-10, -9,9, 18,8, 15,-24, 28,-53, 9,-77], SKIN)
	_poly([-24,-9, 1,-21, 15,-36, 15,-17, 7,2, -10,3, -10,-10], SHADE)
	_poly([-40,-58, -40,-75, -28,-88, -14,-94, 13,-93, 32,-79, 42,-52,
		32,-22, 24,-19, 4,-41, -9,-65, -14,-53, -15,-66, -28,-54, -25,-68], HAIR)
	_poly([-39,-74, -19,-89, 6,-88, 22,-77, 2,-80, -17,-77], Color("315651"))
	_poly([18,-48, 23,-22, 33,-11, 29,-34], HAIR)
	_dot(10, -37, 8, SKIN)
	_dot(10, -36, 4, SHADE)
	_dot(10, -27, 3, Color("fee185"))
	_line(-29, -52, -16, -54, Color("6f4738"), 2.5)
	var eye_x := -24.0 - glance * 5
	if fmod(t, 4.6) > 4.43 or nod > 0.84:
		_stroke([-30,-43, -24,-41, -17,-43], HAIR, 2.4)
	else:
		_oval(-23, -43, 7, 5, Color("fff5cd"))
		_oval(eye_x, -43, 4, 5, HAIR)
		_dot(eye_x-1, -45, 1.3, PAPER)
		_line(-32, -46, -17, -47, HAIR, 2.3)
	_oval(-14, -32, 7, 3, Color("ed946a"))
	_stroke([-34,-23, -30,-22, -25,-24], Color("923e32"), 2)
	_stroke([9,-60, 2,-48, 2,-32, 7,-23], HAIR, 4)
	draw_set_transform(Vector2.ZERO)


func _mei(t: float, pose: Dictionary, busy: bool) -> void:
	var lift := sin(t * 2.1) * 1.6
	var dip: float = pose.get("shift", 0.0)
	var y := 311.0 + lift + dip * 6
	_oval(464, 433, 91, 10, Color("162e2d88"))
	_poly([423,356, 511,349, 500,424, 474,425, 464,379, 448,425, 419,425], Color("1c3d3c"))
	_poly([421,395, 451,397, 446,432, 399,432, 399,424, 417,419], HAIR)
	_poly([472,397, 502,397, 506,432, 459,432, 459,425, 474,419], HAIR)
	_line(423, 404, 446, 405, Color("c5924e"), 3)
	_line(478, 403, 500, 403, Color("c5924e"), 3)
	_umbrella(t, dip, y)
	draw_set_transform(Vector2(0, lift))
	_poly([446,266, 497,267, 525,292, 513,335, 534,386, 481,394,
		449,389, 404,390, 425,340, 423,292], DEEP)
	_poly([450,265, 489,275, 496,318, 480,350, 515,386, 464,391, 412,384,
		434,324, 428,295], COAT)
	_poly([452,279, 446,327, 435,365, 425,381, 415,381, 429,341, 432,304], Color("489688"))
	_poly([477,277, 509,268, 529,281, 532,295, 512,303, 497,290], Color("3a8377"))
	_stroke([452,288, 457,334, 449,388], Color("f5c47b"), 2)
	for j in 4:
		_dot(464, 311 + j * 20, 2.2, ORANGE)
	_poly([512,284, 548,298, 564,353, 527,371, 512,362], Color("593d30"))
	_poly([526,305, 546,303, 558,349, 532,354], Color("995133"))
	_line(534, 314, 550, 311, Color("d28f50"), 3)
	_stroke([495,280, 481,300, 480,347, 505,382], Color("70412e"), 9)
	_box(475, 308, 11, 8, ORANGE)
	_stroke([437,299, 436,338, 411,y+2], Color("164b47"), 29)
	_stroke([437,299, 434,334, 411,y+2], Color("37887c"), 20)
	_line(421,y+4, 408,y+14, Color("ed984a"), 5)
	_oval(413, y-6, 10, 12, SKIN)
	_line(405, y-9, 414, y-9, SHADE, 1.5)
	_line(405, y-5, 414, y-5, SHADE, 1.5)
	if busy:
		_crate(435, 312, 98, 64)
		_stroke([514,297, 537,344, 500,371], DEEP, 27)
		_stroke([514,297, 534,343, 499,366], Color("438e81"), 18)
		_oval(493, 368, 11, 8, SKIN)
	else:
		_stroke([515,295, 528,332, 512,358], DEEP, 29)
		_stroke([513,295, 521,332, 509,354], Color("39766c"), 20)
		_line(502,348, 519,359, Color("e69a4c"), 5)
		_oval(504, 362, 8, 10, SKIN)
		_poly([486,357, 512,364, 505,384, 481,378], Color("194b46"))
		_line(486, 357, 512, 364, Color("e3ae65"), 2.5)
	draw_set_transform(Vector2.ZERO)
	_head(t, pose.get("nod", 0.0), pose.get("gaze", 0.0), lift)
	_poly([443,272+lift, 490,259+lift, 509,273+lift, 476,290+lift, 445,283+lift], Color("e36833"))
	_poly([444,275+lift, 467,276+lift, 495,263+lift, 501,267+lift, 471,282+lift], Color("ffb75d"))
	_poly([491,274+lift, 518,281+lift, 541,275+lift, 574,282+sin(t*3)*4,
		560,290, 570,298, 543,290+lift, 514,296+lift], Color("d65a2c"))


func _screen() -> void:
	_oval(285, 401, 68, 10, Color("20353166"))
	_box(231, 152, 10, 249, DEEP)
	_box(331, 152, 10, 249, DEEP)
	_box(224, 165, 125, 10, Color("654d36"))
	_box(241, 174, 90, 159, Color("244e55"))
	_box(249, 174, 3, 159, Color("98beb0"))
	_box(320, 174, 3, 159, Color("98beb0"))
	_dot(286, 252, 27, PAPER)
	_dot(286, 252, 19, Color("244e55"))
	_line(288, 213, 288, 291, Color("244e55"), 12)
	_line(247, 252, 324, 252, Color("244e55"), 12)
	_line(247, 300, 325, 300, Color("e5b267"), 3)
	_crate(240, 349, 72, 51)


func paint(t: float, pose: Dictionary, blocked: bool, busy: bool, sample_id: int) -> void:
	_horizon(t)
	_pier()
	_visitor(t, sample_id)
	if blocked:
		_screen()
	_mei(t, pose, busy)
	for i in 116:
		var y := 64.0 + fposmod(117.93 * i + t * (193 + i % 4 * 62), 381.0)
		var x := fposmod(233.24 * i - y * 0.24, 636.0)
		_line(x, y, x-2, y+6+i%7, Color("e8faf15d"), 1.0)
	for i in 12:
		var phase := fposmod(t * 1.9 + i * 0.37, 1.0)
		if phase < 0.52:
			_oval(27 + i * 113 % 591, 366 + i*53 % 75, 3 + phase * 16, 1, Color("d1ead7a6"))
