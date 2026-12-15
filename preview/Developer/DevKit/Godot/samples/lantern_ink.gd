extends Node2D
## Original vector artwork in a 1440 x 810 design space. Cache the curves, not the pose.

var _paths := {}


func box(x: float, y: float, w: float, h: float, color: String) -> void:
	draw_rect(Rect2(x, y, w, h), Color(color))


func dot(x: float, y: float, r: float, color: String) -> void:
	draw_circle(Vector2(x, y), r, Color(color), true, -1, true)


func oval(x: float, y: float, rx: float, ry: float, color: String, angle := 0.0) -> void:
	var pts := PackedVector2Array()
	var center := Vector2(x, y)
	for i in 32:
		var t := TAU * i / 32.0
		pts.append(center + Vector2(rx * cos(t), ry * sin(t)).rotated(angle))
	draw_colored_polygon(pts, Color(color))
	pts.append(pts[0])
	draw_polyline(pts, Color(color), 0.8, true)


func pen(x: float, y: float, u: float, v: float, color: String, width := 1.5) -> void:
	draw_line(Vector2(x, y), Vector2(u, v), Color(color), width, true)


func brush(coords: Array, fill: String, outline := "", width := 2.0) -> void:
	var pts := PackedVector2Array()
	for i in range(0, coords.size(), 2):
		pts.append(Vector2(coords[i], coords[i + 1]))
	_paint(pts, fill, outline, width)


## Coordinate pairs draw straight segments. C takes two control points and an endpoint.
func path(spec: String, fill: String, outline := "", width := 2.0) -> void:
	if not _paths.has(spec):
		var words := spec.split(" ", false)
		var pts := PackedVector2Array()
		var i := 0
		while i < words.size():
			if words[i] == "C":
				var a := pts[-1]
				var b := Vector2(float(words[i + 1]), float(words[i + 2]))
				var c := Vector2(float(words[i + 3]), float(words[i + 4]))
				var d := Vector2(float(words[i + 5]), float(words[i + 6]))
				for j in range(1, 15):
					pts.append(a.bezier_interpolate(b, c, d, j / 14.0))
				i += 7
			else:
				pts.append(Vector2(float(words[i]), float(words[i + 1])))
				i += 2
		if pts.size() > 2 and pts[-1].is_equal_approx(pts[0]):
			pts.remove_at(pts.size() - 1)
		_paths[spec] = pts
	_paint(_paths[spec], fill, outline, width)


func _paint(points: PackedVector2Array, fill: String, outline: String, width: float) -> void:
	if fill.is_empty():
		draw_polyline(points, Color(outline), width, true)
		return
	draw_colored_polygon(points, Color(fill))
	var rim := points.duplicate()
	rim.append(points[0])
	draw_polyline(rim, Color(fill if outline.is_empty() else outline), 0.75 if outline.is_empty() else width, true)


func band(x: float, y: float, width: float, height: float, top: String, bottom: String) -> void:
	for j in 75:
		var c := Color(top).lerp(Color(bottom), j / 74.0)
		draw_rect(Rect2(x, y + j * height / 75.0, width, height / 75.0 + 1), c)


func glow(x: float, y: float, radius: int, color: String, alpha: float) -> void:
	var c := Color(color)
	for i in range(20, 0, -1):
		c.a = alpha / 20.0
		draw_circle(Vector2(x, y), i * radius / 20.0, c)


func diamond(x: float, y: float, extent: float, color: String) -> void:
	brush([x, y - extent, x + extent, y, x, y + extent, x - extent, y], color)
