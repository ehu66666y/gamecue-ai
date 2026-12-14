extends Node2D
## Shared shapes for the glasshouse illustration. All coordinates are in the 1280 × 800 canvas.


func block(x: float, y: float, w: float, h: float, ink: String) -> void:
	draw_rect(Rect2(x, y, w, h), Color(ink))


func line(x: float, y: float, u: float, v: float, w: float, ink: String) -> void:
	draw_line(Vector2(x, y), Vector2(u, v), Color(ink), w, true)


func oval(x: float, y: float, rx: float, ry: float, ink: String, angle := 0.0) -> void:
	draw_set_transform(Vector2(x, y), angle, Vector2(1, ry / rx))
	draw_circle(Vector2.ZERO, rx, Color(ink), true, -1, true)
	draw_set_transform(Vector2.ZERO)


func points(values: Array) -> PackedVector2Array:
	var result := PackedVector2Array()
	for i in range(0, values.size(), 2):
		result.append(Vector2(values[i], values[i + 1]))
	return result


func stroke(values: Array, ink: String, w := 2.0) -> void:
	draw_polyline(points(values), Color(ink), w, true)


func shape(values: Array, fill: String, ink := "", w := 1.7) -> void:
	var path := points(values)
	draw_colored_polygon(path, Color(fill))
	if ink != "":
		path.append(path[0])
		draw_polyline(path, Color(ink), w, true)


func curve(values: Array, ink: String, width := 2.0) -> void:
	var p := points(values)
	var path := PackedVector2Array()
	for i in 25:
		path.append(p[0].bezier_interpolate(p[1], p[2], p[3], i / 24.0))
	draw_polyline(path, Color(ink), width, true)


func leaf(start: Vector2, tip: Vector2, width: float, light: String, shade: String) -> void:
	var vein := tip - start
	var side := vein.orthogonal().normalized() * width
	var mid := start + vein * 0.49
	var a := start + vein * 0.21
	var b := start + vein * 0.76
	draw_colored_polygon(PackedVector2Array([start, a + side * 0.73, mid + side, b + side * 0.65,
		tip, b - side * 0.58, mid - side * 0.95, a - side * 0.61]), Color(shade))
	draw_colored_polygon(PackedVector2Array([start, a + side * 0.73, mid + side, b + side * 0.65,
		tip, mid + side * 0.1]), Color(light))
	draw_line(start, start + vein * 0.77, Color("fff4ba42"), maxf(width * 0.105, 0.85), true)


func flower(at: Vector2, radius: float, shade: String) -> void:
	for j in 5:
		var angle := j * TAU / 5.0 + 0.4
		var center := at + Vector2.from_angle(angle) * radius * 0.62
		oval(center.x, center.y, radius * 0.61, radius * 0.36, shade, angle)
	oval(at.x, at.y, radius * 0.34, radius * 0.34, "edab35")


func fruit(index: int, at: Vector2, s := 1.0) -> void:
	var x := at.x
	var y := at.y
	if index == 0:
		oval(x, y + s, 30*s, 28*s, "8a3e28")
		oval(x - s, y, 28.5*s, 26.4*s, "df5f25")
		oval(x - 4*s, y - 4*s, 24*s, 22*s, "f78a25")
		oval(x - 8*s, y - 8*s, 17*s, 14*s, "ffab32")
		oval(x - 16*s, y - 11*s, 6*s, 3*s, "ffe28b", -0.64)
		oval(x - 21*s, y - 3*s, 2*s, 2*s, "ffdf75")
		for p in [Vector2(9,10), Vector2(13,16), Vector2(19,8), Vector2(4,20), Vector2(-12,14)]:
			oval(x + p.x*s, y + p.y*s, 1.5*s, 1.2*s, "c855268c")
		oval(x + s, y - 21*s, 6*s, 2.5*s, "b54c1d")
		line(x + s, y - 22*s, x - 2*s, y - 35*s, 4*s, "51381d")
		leaf(at + Vector2(0, -28)*s, at + Vector2(27, -39)*s, 8*s, "a6c55b", "4c813e")
	else:
		# A blushed pear with a narrow neck and a wider base.
		oval(x, y + 10*s, 26*s, 24*s, "725027")
		oval(x - 4*s, y - 12*s, 16*s, 20*s, "725027", -0.18)
		oval(x - s, y + 9*s, 24*s, 23*s, "d2a527")
		oval(x - 4*s, y - 11*s, 14*s, 19*s, "d2a527", -0.17)
		oval(x - 6*s, y + 5*s, 19*s, 20*s, "efcd41")
		oval(x - 7*s, y - 10*s, 11*s, 18*s, "efcd41", -0.14)
		oval(x - 11*s, y - 5*s, 7*s, 17*s, "f8df60", 0.2)
		oval(x - 13*s, y + 4*s, 5*s, 9*s, "fff1a2", 0.23)
		oval(x + 10*s, y + 14*s, 11*s, 11*s, "ee8b3675")
		for p in [Vector2(9,15), Vector2(12,7), Vector2(17,14), Vector2(12,21)]:
			oval(x + p.x*s, y + p.y*s, 1.3*s, 1.2*s, "a36328a8")
		line(x - 5*s, y - 29*s, x + s, y - 43*s, 4*s, "51381d")
		leaf(at + Vector2(-2, -37)*s, at + Vector2(-29, -47)*s, 8*s, "98b95c", "53823c")
