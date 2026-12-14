extends Control
## A small, resolution-independent stage. Distances and the illustration share one layout.
const MEI_X := 137.0
const SLOTS := [339.0, 612.0]
var flipped := false
var held := ""
var focus := ""


class Rain extends Control:
	var seconds := 0.0
	var next := 0.0

	func _process(delta: float) -> void:
		seconds += delta
		if seconds >= next:
			next = seconds + 1.0 / 24.0
			queue_redraw()

	func _draw() -> void:
		for i in 83:
			var t := fmod(seconds * (0.56 + i % 7 * 0.04) + i * 0.618, 1.0)
			var drop := Vector2(113 + (i * 137) % 621 - 55 * t, 145 + 341 * t)
			var veil := sin(t * PI) * 0.27
			draw_line(drop, drop + Vector2(-2, 9 + i % 8), Color(1, 0.97, 0.85, veil), 1, true)


func _ready() -> void:
	var rain := Rain.new()
	rain.size = Vector2(782, 506)
	rain.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(rain)


static func distance_to_mei(slot: int) -> float:
	return (SLOTS[slot] - MEI_X) * 0.01


func rack(reverse: bool, bag: String, selected: String) -> void:
	flipped = reverse
	held = bag
	focus = selected
	queue_redraw()


func _rect(x: float, y: float, w: float, h: float, hex: String) -> void:
	draw_rect(Rect2(x, y, w, h), Color(hex))


func _line(x: float, y: float, u: float, v: float, hex: String, width := 1.5) -> void:
	draw_line(Vector2(x, y), Vector2(u, v), Color(hex), width, true)


func _poly(points: Array, hex: String) -> void:
	var path := PackedVector2Array()
	for i in range(0, points.size(), 2):
		path.append(Vector2(points[i], points[i + 1]))
	draw_colored_polygon(path, Color(hex))
	draw_polyline(path, Color(hex), 1.0, true)


func _wash(top: int, bottom: int, c1: String, c2: String) -> void:
	var a := Color(c1)
	var b := Color(c2)
	draw_polygon(PackedVector2Array([Vector2(0, top), Vector2(783, top), Vector2(783, bottom), Vector2(0, bottom)]),
		PackedColorArray([a, a, b, b]))


func _town(rng: RandomNumberGenerator) -> void:
	_wash(0, 358, "315b62", "e6d7b0")
	draw_circle(Vector2(559, 216), 59, Color("ffe7b622"), true, -1.0, true)
	draw_circle(Vector2(559, 216), 44, Color("fff0ca"), true, -1.0, true)
	for layer in 3:
		var hill := [0, 400]
		for x in range(0, 788, 4):
			var p := x * 0.011 + layer * 1.8
			hill.append(x)
			hill.append(266 + layer * 30 + cos(p) * 36 + sin(p * 2.04) * 18 + cos(p * 4.1) * 4 + rng.randf_range(-2, 2))
		hill.append_array([784, 400])
		_poly(hill, ["8da8a1", "739694", "517e82"][layer])
	_wash(317, 365, "cdcfba00", "ddcfb1")
	for i in 13:
		var x := i * 66 - 12
		var roof := rng.randi_range(304, 342)
		var wall := rng.randi_range(54, 78)
		_rect(x, roof, wall, 365 - roof, "597c7c")
		_poly([x-10,roof+3, x+9,roof-4, x+18,roof-17, x+wall-9,roof-17, x+wall+4,roof-3, x+wall+13,roof, x+wall+1,roof+6, x-4,roof+6], "355e66")
		for n in 3:
			_rect(x+7+n*16, roof+10, 8, 12, "e9b27c" if rng.randf() < 0.47 else "40636c")
	# Distant sail and three swifts.
	_wash(362, 528, "99b5ad", "32676d")
	for i in 135:
		var x := rng.randf_range(0, 718)
		var y := rng.randf_range(363, 518)
		_line(x, y, x+rng.randf_range(4, 58), y, "ebdfb875" if absf(x-554) < 74 else "bcd2c646", 1.2)
	_line(462, 292, 462, 385, "4d6a6a", 3)
	_poly([458,301, 458,368, 415,365, 432,339, 447,306], "ecd2a8")
	for i in range(1, 5):
		_line(448-i*6, 304+i*12, 458, 306+i*12, "b79f808c", 1.3)
	_poly([401,374, 429,379, 487,379, 501,373, 487,387, 419,387], "30545b")
	for bird in [Vector2(322, 210), Vector2(355, 197), Vector2(388, 225)]:
		draw_polyline(PackedVector2Array([bird+Vector2(-11,-5), bird+Vector2(-4,-4), bird,
			bird+Vector2(5,-6), bird+Vector2(12,-7)]), Color("264750"), 2.0, true)


func _pier(rng: RandomNumberGenerator) -> void:
	_wash(0, 193, "10252b", "10252b00")
	_poly([0,0, 783,0, 783,54, 637,71, 340,89, 0,152], "183137")
	for i in 18:
		var x := i*45
		var bottom := 156 - 0.135*x
		_line(x, 0, x+14, bottom, "2e4849", 6)
	_line(0,148,783,44,"1c3236",24)
	_line(0,161,783,57,"c09165",3)
	_wash(0, 166, "102328d0", "10232800")
	_rect(0, 417, 782, 19, "264448")
	_rect(0, 416, 782, 4, "957862")
	for x in [19, 190, 484, 739]:
		_rect(x, 403, 17, 115, "28444a")
		_rect(x-2, 403, 21, 7, "ba905f")
	_rect(0, 471, 782, 8, "294952")
	for x in [0, 737]:
		_rect(x, 50 if x else 135, 33, 480, "21363b")
		_rect(x+29, 68 if x else 160, 3, 435 if x else 360, "996c48")
	_wash(506, 720, "694f42", "142930")
	for i in 6:
		var y := 507 + i * i * 5
		_line(0,y,782,y,"251e24",3)
		_line(0,y+2,782,y+2,"c28c534d")
	for i in 68:
		var x := rng.randf_range(0, 691)
		var y := rng.randf_range(515, 677)
		_line(x,y,x+rng.randf_range(8,80),y,"e7ba7024")
	# Paper lantern.
	_line(673,59,673,141,"302a28",3)
	for i in [76, 60, 43]:
		draw_circle(Vector2(673,172), i, Color("ffd17e12"), true, -1.0, true)
	_rect(656, 134, 34, 76, "573331")
	draw_circle(Vector2(673,172), 34, Color("cb5836"), true, -1.0, true)
	draw_circle(Vector2(669,172), 29, Color("ed9860"), true, -1.0, true)
	for i in range(-3,4):
		var w := sqrt(34*34 - i*i*81)
		_line(673-w,172+i*9,673+w,172+i*9,"9138327a",1.2)
	_line(673,210,671,244,"b15234",4)
	_line(673,211,673,220,"e4af5e",6)


func _keeper() -> void:
	# Mei stands at the left end of the rack, looking towards the two parasols.
	_poly([0,552, 21,431, 58,386, 101,370, 137,388, 165,425, 191,531, 159,610, 0,610], "153139")
	_poly([76,376, 102,336, 144,337, 138,386, 148,410, 90,409], "cd8964")
	_poly([78,318, 95,284, 147,288, 162,310, 163,326, 173,343, 163,346, 160,361, 149,371, 122,363, 98,344], "e9b282")
	draw_circle(Vector2(75,267), 31, Color("192d34"), true, -1.0, true)
	draw_circle(Vector2(108,303), 57, Color("192d34"), true, -1.0, true)
	_poly([68,282, 118,257, 152,269, 169,302, 152,296, 129,312, 121,339, 109,352, 121,369, 87,361, 59,330], "192d34")
	_poly([135,307, 153,297, 160,312, 161,327, 155,355, 140,350, 127,334], "e9b282")
	_poly([126,297, 139,301, 129,321, 126,336, 123,317], "1d3035")
	_line(145,319,156,318,"704534",2.4)
	_line(148,326,156,325,"543632",2.4)
	_line(159,352,152,352,"ac5546",2.0)
	draw_circle(Vector2(119,338), 8, Color("da976b"), true, -1.0, true)
	_line(118,343,118,364,"f4cd86",1.7)
	draw_circle(Vector2(118,362), 3.6, Color("f9da9a"), true, -1.0, true)
	draw_arc(Vector2(108,300), 48, 3.38, 5.04, 24, Color("415456"), 2.4, true)
	_line(44,291,111,261,"dbaf6c",3.5)
	draw_circle(Vector2(59,283), 9, Color("db5a42"), true, -1.0, true)
	draw_circle(Vector2(70,278), 7, Color("e28b65"), true, -1.0, true)
	draw_circle(Vector2(62,276), 3, Color("ffe4a7"), true, -1.0, true)
	_poly([19,412, 84,367, 134,413, 141,376, 163,405, 158,469, 182,538, 23,543], "346060")
	_poly([86,358, 138,404, 141,378, 151,390, 134,456, 77,374], "efc796")
	_poly([76,362, 139,420, 146,411, 130,468, 52,377], "27474c")
	_poly([22,414, 66,390, 91,411, 118,471, 194,464, 210,514, 119,548, 29,526], "437371")
	_poly([24,446, 54,462, 110,505, 190,480, 210,514, 119,553, 14,520], "254b51")
	_line(188,465,202,516,"d7b275",4)
	_line(177,467,192,521,"ac9368",1)
	for i in 4:
		draw_circle(Vector2(185+3*i,472+11*i),2.2,Color("f3d499"),true,-1,true)
	_poly([193,470, 224,451, 242,451, 240,459, 213,479, 197,484], "e8ab7b")
	_poly([0,526, 195,536, 244,659, 0,666], "1d343b")
	_poly([21,538, 75,551, 113,547, 191,546, 125,567, 26,555], "27464a")
	_poly([44,566, 103,574, 143,568, 207,559, 125,591, 60,589], "223d43")


func _parasol(slot: int, red: bool, selected: bool) -> void:
	var x: float = SLOTS[slot]
	draw_set_transform(Vector2(x, 398))
	_line(-5,2,-5,165,"302b28",9)
	_line(-7,2,-7,165,"c99b61",3)
	_rect(-60, 146, 120, 13, "382c27")
	_rect(-61, 146, 121, 3, "b48d57")
	_rect(-35, 157, 70, 13, "29272a")
	if selected:
		draw_arc(Vector2.ZERO, 129, 0, TAU, 90, Color("ffdb93"), 2.2, true)
		draw_arc(Vector2.ZERO, 134, 0, TAU, 90, Color("ffdb9373"), 1, true)
		_poly([-8,-148, 0,-156, 8,-148, 0,-140], "ffdf9d")
	draw_set_transform(Vector2(x, 398), -0.16 if red else 0.12, Vector2(1, 0.84))
	var dark := Color("8d3029") if red else Color("193654")
	var light := Color("f08357") if red else Color("5a91ae")
	var hub := Vector2(-17, -37)
	for i in 32:
		var t := TAU * i / 32
		var a := Vector2.from_angle(t) * 118
		var b := Vector2.from_angle(t + TAU/32) * 118
		var panel := dark.lerp(light, clampf(0.56 - a.y * 0.003 + (i % 2) * 0.1, 0, 1))
		draw_colored_polygon(PackedVector2Array([hub, a, b]), panel)
		draw_line(hub, a, Color("f1cf9c6d"), 1.2, true)
		draw_line(a,b,Color("f9d191"),2.2,true)
		for s in [0.76, 0.81, 0.95]:
			draw_line(hub.lerp(a,s),hub.lerp(b,s),Color("ffe3ac86"),1.5,true)
		draw_circle(hub.lerp(a,0.88), 1.9, Color("f7dba7"), true, -1, true)
	# The paper carries a small plum branch.
	draw_polyline(PackedVector2Array([Vector2(96,62),Vector2(66,39),Vector2(54,20),
		Vector2(22,8),Vector2(6,-7)]), Color("582e2bba" if red else "1b385abf"), 3.5, true)
	_line(54,20,57,-19,"352d325d",2.7)
	for flower in [Vector2(38,10),Vector2(57,-11),Vector2(71,45),Vector2(15,3),Vector2(61,24)]:
		for i in 5:
			draw_circle(flower+Vector2.from_angle(i*TAU/5)*5, 4.8, Color("fff0c7d9"), true, -1, true)
		draw_circle(flower, 3, Color("ba7841"), true, -1, true)
	draw_circle(hub, 10, Color("4a3026"), true, -1, true)
	draw_circle(hub, 6, Color("deb77c"), true, -1, true)
	draw_set_transform(Vector2.ZERO)


func _draw() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 42061
	_town(rng)
	_pier(rng)
	_keeper()
	for slot in 2:
		var red := (slot == 0) != flipped
		var id := "red" if red else "blue"
		if held != id:
			_parasol(slot, red, id == focus)
	_wash(625, 720, "12293000", "122930")
	_rect(0, 645, 783, 75, "142c32")
	_line(45,645,737,645,"b2976c",1.0)
	_rect(782, 0, 498, 720, "f7f1df")
	_rect(782, 0, 4, 720, "c39057")
	_rect(793, 0, 1, 720, "c3905780")
	for y in [211, 446]:
		_line(831,y,1232,y,"c9bea5",1)
		_poly([1025,y, 1031,y-4, 1037,y, 1031,y+4], "b08659")
