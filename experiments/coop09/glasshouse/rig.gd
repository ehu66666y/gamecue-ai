extends "res://glasshouse/paint.gd"
## The rail follows the physics clock. Tweens only animate a released basket or a message.

const Lesson := preload("res://glasshouse/lesson.gd")
var game: Lesson
var hovering := -1
var _phase := 0.0
var _note := 1.0
var _return := 0.0
var _actor := 0
var _fruit := 0
var _filled := false
var _rail_tween: Tween
var _note_tween: Tween
var _epoch := 0


func _ready() -> void:
	game.returning.connect(_retract)


func _retract(actor: int, item: int, at: float, filled: bool) -> void:
	if _rail_tween:
		_rail_tween.kill()
	_actor = actor
	_fruit = item
	_return = at
	_filled = filled
	_rail_tween = create_tween()
	_rail_tween.tween_property(self, "_return", 0.0, 0.3+at*0.64).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)


func signal_hint() -> void:
	if _note_tween:
		_note_tween.kill()
	_note = 0.0
	_note_tween = create_tween()
	_note_tween.tween_property(self, "_note", 1.0, 0.88).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)


func _process(delta: float) -> void:
	if game.epoch != _epoch:
		_epoch = game.epoch
		if _rail_tween:
			_rail_tween.kill()
		if _note_tween:
			_note_tween.kill()
		_return = 0.0
		_note = 1.0
	_phase = fmod(_phase + delta, 400.0)
	queue_redraw()


func _draw() -> void:
	_draw_blind()
	for actor in [1, 2]:
		if game.sees(actor):
			_ray(actor)
		elif actor == 2 and not game.raised and not game.moving_blind and game.picked != 3 and game.permitted:
			for offset in [0, 9, 18]:
				draw_arc(Vector2(947,302),10+offset+sin(_phase*3.0)*1.5,-0.59,0.59,16,
					Color("ffedb4"),2.8,true)
	for i in 2:
		if not game.available(i):
			continue
		var center: Vector2 = Lesson.FRUIT[i]
		oval(center.x+4, center.y+9, 33, 30, "192f29a6")
		if i == game.selected:
			_focus(center)
		elif i == hovering:
			draw_arc(center, 39, 0, TAU, 44, Color("f9e8b0"), 2.6, true)
		fruit(i, center)
	for actor in [1, 2]:
		if actor == game.winner:
			_basket(actor, game.selected, game.progress, false)
		elif _actor == actor and _return > 0.0:
			_basket(actor, _fruit, _return, _filled)
		else:
			_basket(actor, game.selected, 0.0, false)
	if _note < 1.0:
		var pos := Vector2(256,265).bezier_interpolate(Vector2(408,116),Vector2(864,118),Vector2(1024,258), _note)
		var x := pos.x
		var y := pos.y
		shape([x-20,y-9,x+20,y-1,x-15,y+9], "fdf1c7", "685336")
		shape([x-16,y+7,x+20,y-1,x-2,y+15], "e7ac59", "685336")
	for i in 14:
		var t := i*7.1
		var x := 140 + fmod(i*321.7,1000) + cos(_phase*0.6+t)*12
		var y := 143 + fmod(i*121.1,190) + sin(_phase*0.7+t)*12
		var r := 1.2 + sin(_phase*2.1+t)*0.8
		oval(x,y,r,r,"fffaceba")


func _draw_blind() -> void:
	var x := Lesson.BLIND_X
	var edge := game.blind_edge
	block(x-45, 137, 105, edge-126, "1a33294d")
	block(x-51, 135, 102, edge-135, "99653d")
	var y := edge-10
	var band := 0
	while y >= 145:
		block(x-50, y, 100, 9, "d39752" if band%3 else "c98849")
		line(x-49, y, x+49, y, 2.5, "f2c379")
		line(x-47, y+6, x+48, y+6, 1.5, "b5773b")
		y -= 10
		band += 1
	for offset in [-36.0,36.0]:
		block(x+offset-2,143,6,edge-142,"825035")
		block(x+offset,143,2,edge-142,"d7ab69")
	block(x-57,132,114,20,"573c2e")
	block(x-56,135,112,12,"a8663c")
	block(x-55,135,110,4,"eab670")
	for u in [x-52,x+52]:
		oval(u,142,7,10,"47382b")
		oval(u,142,4,7,"b9844c")
	block(x-54,edge-5,108,11,"613e2b")
	block(x-53,edge-5,106,4,"b27a46")
	line(x+60,144,x+60,244,2.5,"744c2f")
	draw_arc(Vector2(x+60,254),10,0,TAU,20,Color("784827"),5,true)
	draw_arc(Vector2(x+60,254),10,0,TAU,20,Color("f3c378"),2.3,true)
	if edge > 300:
		oval(x,253,25,26,"704a2d")
		oval(x,253,22,23,"395645")
		leaf(Vector2(x-1,269),Vector2(x+9,237),7,"e6c17a","c6894d")
		leaf(Vector2(x-1,266),Vector2(x-14,249),5.5,"e6c17a","c6894d")


func _ray(actor: int) -> void:
	var a: Vector2 = Lesson.EYES[actor]
	var b: Vector2 = Lesson.FRUIT[game.selected]
	var dir := a.direction_to(b)
	var d := 49.0 + fmod(_phase*11,13.0)
	while d < a.distance_to(b)-50:
		var point := a + dir*d
		oval(point.x,point.y,3,3,"25473f99")
		oval(point.x,point.y,1.9,1.9,"fff2c9")
		d += 13.0


func _focus(center: Vector2) -> void:
	var r := 42.0+sin(_phase*2.9)*1.8
	var ink := Color("fff0be") if game.permitted else Color("d3bea5")
	draw_arc(center,r,0,TAU,64,Color("26382896"),5.3,true)
	draw_arc(center,r,0,TAU,64,ink,2.0,true)
	for i in 4:
		var angle := i*PI*0.5
		draw_arc(center,r+4,angle-0.14,angle+0.14,9,ink,3.0,true)
	var x := center.x
	var y := center.y-r-18
	shape([x-10,y-5,x+10,y-5,x,y+7], "ffe39a", "594a2f")


func _basket(actor: int, index: int, at: float, filled: bool) -> void:
	var home := 302.0 if actor == 1 else 983.0
	var end: Vector2 = Lesson.FRUIT[index]
	var x := lerpf(home,end.x,smoothstep(0.0,0.73,at))
	var y := lerpf(167.0,end.y+14,smoothstep(0.73,1.0,at))
	oval(x,131,10,10,"3c4130")
	oval(x,131,7,7,"c7964b")
	oval(x,131,3,3,"573c2c")
	line(x,140,x-29,y,2.6,"63462b")
	line(x,140,x+29,y,2.6,"63462b")
	oval(x,y,34,7,"64432c")
	if filled:
		fruit(index,Vector2(x,y-4),0.56)
	shape([x-33,y,x+33,y,x+22,y+23,x-22,y+23],"ae6c38","533927",2.3)
	for i in 3:
		line(x-31+3*i,y+3+i*7,x+31-3*i,y+3+i*7,3,"e8a954")
	for i in range(-2,3):
		line(x+i*12,y+1,x+i*9,y+22,2.1,"7f4c2e")
	line(x-34,y,x+34,y,5,"563d2b")
	line(x-33,y-1,x+33,y-1,3,"f3c77c")
	shape([x-9,y-1,x+9,y-1,x+8,y+17,x,y+22,x-8,y+17],"b94931" if actor == 1 else "397257")
	oval(x,y+7,2.8,2.8,"fff0bd")
