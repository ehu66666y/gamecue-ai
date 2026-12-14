extends "res://glasshouse/paint.gd"
## Mirrored at Jun's station. The near eye stays on the ray origin.

var mei := true
var turning := false
var _blink := false
var _angle := 0.0
var _elapsed := 0.0


func _process(delta: float) -> void:
	_elapsed += delta
	var next := fmod(_elapsed + (1.4 if mei else 0.2), 3.7 if mei else 4.8) < 0.125
	if turning:
		_angle += delta * 6.9
	if next != _blink or turning:
		_blink = next
		queue_redraw()


func _draw() -> void:
	var skin := "edb37e" if mei else "d09968"
	var shadow := "c67850" if mei else "a15b41"
	var hair := "402f2a" if mei else "3f3529"
	var apron := "326b6b" if mei else "456844"
	var cloth := "f1d798" if mei else "dd9a46"
	oval(6,136,79,11,"2037316f")
	# Trousers, boots and apron with a leaf stitched into the pocket.
	for x in [-23, 19]:
		block(x-11,93,25,43,"2c4948")
		oval(x+5,131,21,10,"4e3526")
		oval(x+9,129,15,5,"75543b")
		line(x-16,137,x+24,137,3,"382d23")
	if mei:
		oval(-34, 11, 30, 47, hair, 0.3)
		oval(-42, 39, 20, 26, "52362e", -0.5)
		oval(-49, 59, 13, 20, hair, 0.24)
		oval(-51, 78, 8, 11, "5e3428", -0.22)
		line(-61,68,-42,73,6,"be5244")
	oval(-2,75,43,54,"40402b")
	oval(-3,74,41,51,cloth)
	oval(27,66,21,31,cloth,-0.43)
	line(29,67,62,75,20,shadow)
	oval(60,76,12,11,skin)
	shape([-32,52,21,43,37,113,-39,118],apron,"293f37",2.1)
	block(-31,57,55,4,"78a482")
	line(-26,61,-31,38,8,apron)
	line(19,58,16,34,8,apron)
	oval(-24,59,3,3,"dfaf55")
	oval(19,58,3,3,"dfaf55")
	shape([-21,81,14,78,16,101,0,108,-19,104], "437b6b" if mei else "69834b", "d1b56e", 1.5)
	leaf(Vector2(-4,99),Vector2(9,84),5,"ffe3a0","d3b968")
	line(-4,99,-7,88,1.2,"f9d896")
	oval(1,34,15,16,shadow)
	# Head and hair. Keep both expressions readable at a narrow window.
	oval(-5,-12,52,54,hair)
	oval(4,-4,48,47,hair)
	oval(6,1,46,43,shadow)
	oval(8,-1,44,41,skin)
	oval(15,6,38,27,"f7d59846")
	oval(-35,7,13,15,shadow)
	oval(-35,6,10,12,skin)
	oval(-34,9,5,6,shadow)
	oval(-28,-14,15,21,hair,-0.4)
	oval(-6,-36,34,18,hair,-0.33)
	oval(28,-34,22,15,hair,0.57)
	oval(41,-24,10,13,hair,-0.49)
	if mei:
		_scarf()
	else:
		_hat()
	oval(3,13,10,5,"d26b526e",-0.21)
	oval(41,11,6,4,"b9654b6b",0.18)
	for x in [15,39]:
		curve([x-8,-10,x-5,-14,x+1,-14,x+5,-11],hair,2.5)
		if _blink:
			line(x-5,0,x+5,1,2.6,"352e21")
		else:
			oval(x,0,4.1,6.1,"292d22")
			oval(x+1,-2,1.4,1.6,"fff1c8")
	if not mei:
		for x in [13,39]:
			draw_arc(Vector2(x,0),11.5,0,TAU,28,Color("333a2f"),2.5,true)
		line(1,-4,-26,-4,2.6,"333a2f")
		line(23,-2,29,-2,2.5,"333a2f")
	else:
		for x in [0, 5, 10]:
			oval(x,16-(x%3),1,1,"b86942")
	stroke([28,4,31,9,27,10],shadow,2.1)
	curve([18,17,23,22,30,21,32,16],"75432d",2.3)
	_winch(skin, shadow, cloth)


func _scarf() -> void:
	shape([-57,-5,-64,-31,-52,-56,-31,-70,-4,-70,25,-61,41,-42,
		18,-46,-14,-38,-36,-21,-46,4],"ab4435","6c372d",2.0)
	shape([-58,-27,-49,-52,-30,-66,-6,-66,22,-59,32,-48,
		7,-53,-24,-43,-45,-24,-52,-3],"db6650")
	oval(-51,-42,12,22,"ae3f35",-0.59)
	leaf(Vector2(-50,-37),Vector2(-81,-63),11,"e77750","b63e32")
	leaf(Vector2(-52,-36),Vector2(-81,-24),10,"df6250","ae4135")
	oval(-54,-40,10,9,"ea8157")
	for at in [Vector2(-34,-45),Vector2(-18,-55),Vector2(2,-60),Vector2(-44,-30)]:
		oval(at.x,at.y,2.5,2.5,"ffcd8a")
	curve([-48,-8,-28,-39,13,-49,29,-45],"efa967",2.7)


func _hat() -> void:
	oval(-6,-50,51,31,"2a473d",-0.07)
	oval(-7,-53,48,25,"416b56",-0.06)
	oval(-11,-75,7,5,"253f37")
	curve([-9,-76,5,-71,13,-61,13,-46],"7c9a6e",2.0)
	line(-53,-48,-39,-50,3,"91aa72")
	shape([-51,-45,18,-48,61,-39,67,-32,48,-26,-11,-34,-48,-34],
		"2e4e41","273f36",2)
	shape([-34,-43,17,-45,56,-37,60,-34,49,-32,3,-39],"6f9062")
	leaf(Vector2(20,-50),Vector2(33,-64),5.5,"ffdd80","dfa148")


func _winch(skin: String, shadow: String, cloth: String) -> void:
	var x := 63.0
	var y := 80.0
	block(x-8,81,16,65,"613d28")
	block(x-5,89,7,56,"b0733d")
	oval(x,y,31,31,"324a38")
	oval(x,y,27,27,"b78044")
	oval(x,y,22,22,"5c412c")
	for i in 6:
		var v := Vector2.from_angle(i*PI/3.0 + _angle) * 24
		line(x,y,x+v.x,y+v.y,4,"d5a357")
	oval(x,y,7,7,"f3c579")
	var grip := Vector2(x,y) + Vector2.from_angle(2.4+_angle) * 18
	oval(grip.x,grip.y,6,6,"583b2a")
	# Two links meet at a bent elbow before the hand reaches the crank.
	var elbow := Vector2(-21,89) + (grip - Vector2(49,90))*0.28
	line(-32,63,elbow.x,elbow.y,31,"674f33")
	line(-32,63,elbow.x,elbow.y,28,cloth)
	oval(-32,63,15,15,cloth)
	line(elbow.x,elbow.y,grip.x-5,grip.y+6,20,shadow)
	line(elbow.x,elbow.y-2,grip.x-5,grip.y+3,17,skin)
	oval(elbow.x,elbow.y,17,15,cloth)
	line(elbow.x+7,elbow.y-11,elbow.x+9,elbow.y+11,5,"f2dc9e")
	oval(grip.x-4,grip.y+4,12,11,shadow)
	oval(grip.x-4,grip.y+2,11,10,skin)
	oval(grip.x-1,grip.y-4,5.5,5,skin)
