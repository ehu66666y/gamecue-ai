extends "lantern_ink.gd"
## Painted flats. The view through the window is a different value from the dark shelving.

const WOOD := "482a2a"
const BEAM := "261c29"
const GOLD := "d6924e"
var _rng := RandomNumberGenerator.new()


func _draw() -> void:
	_rng.seed = 18421
	box(0, 0, 1440, 810, "241e26")
	_window()
	_lantern()
	_shelves()
	_counter()
	_ledger()


func _window() -> void:
	band(0, 0, 845, 512, "152c44", "5e989c")
	glow(685, 128, 148, "d8eee3", 0.18)
	dot(685, 128, 43, "ffe8b5")
	path("578 137 C 612 131 635 136 657 126 C 681 116 703 124 708 132 799 139", "9ebfbb99")
	path("32 218 C 91 208 157 227 209 210 C 274 187 268 211 328 206 475 224", "bbdfcc38")
	for i in 61:
		dot(_rng.randf_range(55, 787), _rng.randf_range(40, 315), _rng.randf_range(0.5, 1.6), "ffe9be85")
	for i in 16:
		var px := i * 58 - 22
		var py := 334 + _rng.randi_range(-56, 35)
		box(px, py, 60, 187, "3d6878")
		brush([px - 10, py, px + 29, py - 23, px + 68, py], "35596b")
		for j in 3:
			if _rng.randf() < 0.69:
				box(px + 9 + 15 * j, py + 11, 7, 17, "ffc27ca8")
	for i in 4:
		var px := i * 219 - 40
		var py := 379 + (i % 2) * 32
		box(px, py, 229, 108, "243f53")
		for j in 11:
			box(px + 13 + 18 * j, py + 12, 14, 43, "df9363" if i % 2 == 0 else "6d6160")
		pen(px, py + 31, px + 218, py + 31, "493c45", 4)
		brush([px - 20, py + 2, px + 21, py - 11, px + 70, py - 46,
			px + 139, py - 46, px + 192, py - 11, px + 240, py + 2], "1c364b")
		pen(px - 13, py, px + 225, py, "72838a", 4)
		for j in 12:
			pen(px + 74 + 5 * j, py - 43, px + 13 + 17 * j, py - 6, "365065", 1)
	box(0, 443, 825, 80, WOOD)
	box(0, 442, 825, 5, "ad6740")
	for x in [16, 268, 586, 795]:
		box(x - 11, 0, 19, 445, BEAM)
		box(x - 8, 0, 4, 443, "63403a")
		box(x + 7, 0, 2, 442, "966952")
	box(0, 0, 816, 30, BEAM)
	box(0, 27, 819, 5, "815046")
	for i in 16:
		pen(i * 50 + 6, 31, i * 50 + 30, 55, BEAM, 5)
		pen(i * 50 + 30, 55, i * 50 + 54, 31, BEAM, 5)
	box(0, 54, 819, 9, BEAM)
	box(0, 55, 819, 2, "88523d")
	box(0, 0, 29, 544, BEAM)
	box(6, 0, 4, 517, "70413a")
	path("30 60 30 141 C 60 132 95 95 99 60", "3a2325", BEAM)
	path("30 118 C 58 104 71 87 79 60", "", "9f643f", 3)
	box(0, 457, 815, 54, "35272c")
	box(0, 466, 815, 7, "5f3832")
	for i in 76:
		var x := _rng.randf_range(32, 786)
		var y := _rng.randf_range(66, 415)
		pen(x, y, x - 3, y + 17, "c7e8db27", 1.2)


func _lantern() -> void:
	const X := 143
	glow(X, 171, 190, "ff9b42", 0.30)
	pen(X, 0, X, 100, "342428", 5)
	pen(X - 1, 0, X - 1, 100, "b1754c", 1)
	oval(X, 88, 17, 13, BEAM)
	for j in 2:
		pen(X + j * 6 - 3, 245, X + j * 3 - 1, 314, "8e342a", 3)
	dot(X, 297, 10, "e19b47")
	dot(X, 296, 6, "ad3f2c")
	brush([138, 308, 148, 308, 154, 352, 147, 351, 145, 348, 144, 355, 133, 351], "a63f2f")
	for i in 4:
		pen(139 + i * 2, 312, 135 + i * 4, 348, "f28549", 1)
	path("106 97 C 55 122 48 230 104 253 181 253 C 238 227 228 122 180 97", "e77735", BEAM, 4)
	oval(X, 174, 65, 80, "ffb74f")
	oval(X, 172, 49, 76, "ffdf86")
	oval(X, 166, 35, 69, "ffe7a1")
	for j in 12:
		var y := 109 + 12 * j
		var w := sqrt(maxf(0.0, 1.0 - pow((y - 175) / 92.0, 2))) * 73
		pen(X - w, y, X + w, y, "9f442f70", 1.6)
	path("116 98 C 88 115 78 228 116 253", "", "b9543684", 2.5)
	path("170 98 C 198 115 208 228 170 253", "", "b9543684", 2.5)
	path("142 98 C 135 138 135 221 142 253", "", "b9543654", 1.5)
	for y in [91, 249]:
		box(103, y, 80, 13, BEAM)
		box(105, y + 3, 76, 3, GOLD)
		box(111, y - 3, 63, 4, "71352c")
	diamond(X, 174, 29, "a43a2d")
	diamond(X, 174, 23, "ffd77b")
	diamond(X, 174, 18, "a43a2d")
	pen(X, 162, X, 186, "ffd77b", 3.2)
	pen(X - 10, 174, X + 10, 174, "ffd77b", 3.2)


func _shelves() -> void:
	box(776, 0, 193, 526, "342330")
	for x in [771, 942]:
		box(x, 0, 22, 525, WOOD)
		box(x + 1, 0, 3, 514, "986044")
		box(x + 15, 0, 3, 514, "2f2125")
	for j in 4:
		var y := j * 127
		box(792, y + 29, 150, 98, "38252b")
		box(793, y + 35, 146, 85, "633932")
		for i in 4:
			box(797, y + 36 + 19 * i, 138, 2, "502f2a")
		box(768, y + 11, 197, 16, "794332")
		box(768, y + 10, 197, 4, "b26c46")
		box(768, y + 22, 197, 5, "37212a")
	for pair in [[797, 80, 136, 55], [802, 36, 86, 44], [808, 201, 105, 61], [791, 344, 122, 47]]:
		_parcel(pair[0], pair[1], pair[2], pair[3])
	for j in 4:
		var x := 804 + j * 24
		box(x, 281, 22, 61, ["2c4d4d", "34475c", "975040", "648077"][j])
		box(x + 4, 298, 14, 32, "e6c687")
		pen(x + 11, 304, x + 11, 322, "70513e", 2)
		pen(x, 288, x + 21, 288, "cea266", 2)
	_path_plant(867, 470)
	_path_plant(65, 477)


func _parcel(x: float, y: float, w: float, h: float) -> void:
	box(x, y, w, h, "a76742")
	box(x + 2, y, w - 5, h - 7, "c98f5b")
	box(x, y, w, 4, "e6b779")
	pen(x + w * 0.66, y, x + w * 0.66, y + h, "754133", 5)
	pen(x, y + h * 0.55, x + w, y + h * 0.55, "754133", 4)
	brush([x + 10, y + 10, x + 44, y + 6, x + 46, y + 28, x + 12, y + 34], "ecd59e")
	for i in 3:
		pen(x + 16 + i * 6, y + 14, x + 18 + i * 6, y + 26, "965f3b", 1.4)


func _path_plant(x: float, y: float) -> void:
	draw_set_transform(Vector2(x, y))
	for i in 14:
		var a := _rng.randf_range(-1.18, 1.18)
		var n := _rng.randf_range(54, 132)
		var end := Vector2(0, -n).rotated(a)
		pen(0, -7, end.x, end.y - 8, "244038", 3)
		var leaf := end * 0.82
		oval(leaf.x, leaf.y, 10.0, n * 0.32, ["21433f", "38614e", "547652", "2f5549"][i % 4], a)
		pen(leaf.x, leaf.y, end.x, end.y, "9c9c59", 1.1)
	path("-43 -50 -36 5 C -25 14 24 14 36 5 43 -50", "355562", BEAM)
	path("-39 -44 -31 3 C -29 6 -23 7 -16 7 -22 -44", "487881")
	oval(0, -51, 45, 8, "69918f")
	oval(0, -53, 36, 5, "253a42")
	pen(-36, -32, 35, -32, "d7ac68", 3)
	draw_set_transform(Vector2.ZERO)


func _counter() -> void:
	band(0, 513, 965, 302, "a5633e", "532e2b")
	box(0, 509, 959, 6, "dea260")
	for j in 6:
		pen(0, 534 + j * 49, 949, 534 + j * 49, "4e302998", 3)
		pen(0, 538 + j * 49, 949, 538 + j * 49, "d180493e", 2)
	for i in 162:
		var x := _rng.randi_range(0, 907)
		var y := _rng.randi_range(521, 806)
		pen(x, y, minf(948, x + _rng.randi_range(7, 120)), y, "4b2e353a", 1.4)
	oval(105, 571, 90, 16, "4323288f")
	path("55 511 C 42 579 140 597 151 511", "d6d4b5", "493130", 3)
	path("55 511 C 59 565 99 568 104 570 C 71 580 45 545 55 511", "829487")
	oval(103, 510, 48, 11, "efe2bf")
	oval(103, 511, 40, 7, "763d2c")
	pen(57, 528, 145, 528, "4f7572", 4)
	diamond(106, 548, 9, "457074")
	path("149 517 C 181 498 181 552 141 549", "", "dfcfad", 8)
	oval(810, 570, 103, 14, "3c222890")
	draw_set_transform(Vector2(39, 0))
	brush([600, 538, 755, 528, 803, 572, 637, 592], "d89b5d", "4f302a", 2.5)
	brush([600, 533, 754, 522, 803, 566, 637, 587], "f3d69c", "774832", 2)
	brush([602, 534, 754, 522, 706, 563], "f5e5b6", "b88550", 1.5)
	pen(637, 586, 684, 559, "c4915c", 1.5)
	dot(706, 561, 12, "a6372d")
	dot(706, 560, 9, "c95335")
	diamond(706, 560, 6, "f2b16b")
	_bell()


func _bell() -> void:
	draw_set_transform(Vector2(866, 537), 0.14)
	path("-11 -26 C -24 -56 -3 -67 13 -53 C 33 -30 12 -24 7 -26", "", "332333", 10)
	path("-11 -26 C -24 -56 -3 -67 13 -53 C 33 -30 12 -24 7 -26", "", "c94632", 6)
	path("12 -45 C 39 -46 39 -80 64 -75 C 99 -65 65 -43 55 -63 C 44 -67 40 -41 14 -37", "ae3a2c", WOOD)
	dot(0, 0, 41, "362430")
	dot(0, -1, 38, "65898f")
	oval(3, -6, 34, 30, "b3bab2")
	oval(-4, -12, 26, 20, "e6dec0")
	oval(-16, -17, 8, 4, "fff6d9", -0.5)
	path("-38 -2 C -4 6 13 0 38 -9", "", "40535d", 6)
	path("-38 -4 C -4 4 13 -2 38 -11", "", "fff1c9", 2.4)
	dot(-17, 10, 5, "2d393e")
	dot(18, 5, 5, "2d393e")
	path("-17 10 C -7 26 7 20 18 5", "", "2d393e", 3)
	draw_set_transform(Vector2.ZERO)


func _ledger() -> void:
	box(952, 0, 488, 810, "281e27")
	box(955, 0, 6, 810, "a66837")
	box(962, 0, 478, 810, "eee1be")
	band(965, 0, 475, 810, "f7ebce", "ebdaba")
	for i in 2050:
		var x := _rng.randi_range(968, 1439)
		var y := _rng.randi_range(0, 809)
		box(x, y, _rng.randf_range(0.5, 4.2), _rng.randf_range(0.5, 1.5),
			"793b2410" if i % 3 == 0 else "fffaea33")
	for i in 7:
		box(963 + i * 3, 0, 3, 810, "7446250a")
	pen(978, 0, 978, 810, "be976b8a", 1)
	pen(1424, 0, 1424, 810, "be976b8a", 1)
	for y in [28, 782]:
		diamond(978, y, 4, "bd875c")
		diamond(1424, y, 4, "bd875c")
