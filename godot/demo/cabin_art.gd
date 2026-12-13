extends Control
## Hand-drawn room in local game coordinates. Feet follow the actual collision body.
var w
var time := 0.0
var accent := 0.0
var sky := GradientTexture2D.new()
var lamp := GradientTexture2D.new()


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	sky.gradient = Gradient.new()
	sky.gradient.colors = PackedColorArray([Color("213750"), Color("69a2a8"), Color("bea889")])
	sky.gradient.offsets = PackedFloat32Array([0.0, 0.68, 1.0])
	sky.fill_to = Vector2.DOWN
	lamp.gradient = Gradient.new()
	lamp.gradient.colors = PackedColorArray([Color("ffbd61bd"),Color("ff954333"),Color("fb7e2d00")])
	lamp.gradient.offsets = PackedFloat32Array([0.0,0.37,1.0])
	lamp.fill = GradientTexture2D.FILL_RADIAL
	lamp.fill_from = Vector2(0.5,0.5)
	lamp.fill_to = Vector2(1,0.5)
	lamp.width = 256
	lamp.height = 256


func _process(delta: float) -> void:
	time += delta
	queue_redraw()


func box(x, y, width, height, c) -> void:
	draw_rect(Rect2(x,y,width,height), Color(c))


func line(x, y, u, v, c, width := 1.0) -> void:
	draw_line(Vector2(x,y),Vector2(u,v),Color(c),width,true)


func dot(x, y, radius, c) -> void:
	draw_circle(Vector2(x,y), radius, Color(c), true, -1, true)


func shape(coords: Array, c) -> void:
	var pts := PackedVector2Array()
	for i in range(0, coords.size(), 2):
		pts.append(Vector2(coords[i],coords[i+1]))
	draw_colored_polygon(pts, Color(c))


func glow(x, y, r) -> void:
	draw_texture_rect(lamp,Rect2(x-r,y-r,2*r,2*r),false)


func pine(x, y, h, c) -> void:
	line(x,y,x,y-h,c,1.5)
	for i in 5:
		var s: float = (0.06 + 0.026 * i)*h
		var start: float = y-h+h*0.13*i
		shape([x,start,x+s,start+h*0.32,x+1,start+h*0.27,x-s,start+h*0.33],c)


func window() -> void:
	box(231,71,350,182,"1c2029")
	draw_texture_rect(sky, Rect2(241,80,330,151),false)
	shape([241,160,275,141,302,153,370,117,424,152,497,124,547,149,571,145,571,230,241,230],"405f76")
	shape([241,178,278,151,330,177,363,167,425,186,488,163,532,174,571,162,571,230,241,230],"335268")
	for i in 21:
		pine(249+i*15,203,24+abs(sin(i*1.4))*28,"284757")
	box(241,200,330,31,"446f7a")
	for i in 28:
		box(257+fmod(i*79+time*9,270),202+(i*7)%30,4+i%21,1,"89c1b765")
	pine(265,231,128,"203442")
	pine(290,231,85,"244251")
	pine(546,231,108,"1c3441")
	pine(526,231,80,"274452")
	for i in 136:
		var y := fmod(i*77.27+time*(170+(i%6)*20),136.0)
		var x := 246+fposmod(i*67.31-y*0.25,318.0)
		line(x,82+y,x-2.5,92+y,"cef5f438",1.1)
	for x in [241,349,457,565]:
		box(x,77,7,159,"362d32")
		box(x+7,77,2,159,"916044")
	box(241,138,327,6,"433435")
	box(228,231,358,11,"2e252b")
	box(228,231,358,3,"c18859")
	for x in [235,574]:
		shape([x-16,73,x+17,73,x+2,164,x+11,225,x-9,221,x-13,160],"854137")
		line(x-5,82,x,160,"c16d4b",3)
		line(x-9,162,x+5,162,"e9b66a",4)


func room() -> void:
	box(0,0,1000,352,"292632")
	for j in 12:
		var y := 55+j*19
		box(0,y,1000,17,["513637","553839","60403b","513538"][j%4])
		box(0,y,1000,1,"946040")
		for i in 8:
			box(i*123+j%3*20,y+6+i%4,30+8*((i+j)%6),1,"3d2c31")
	for x in [18,206,575,695,811,967]:
		box(x,52,18,239,"33282b")
		box(x,52,3,239,"825043")
	window()
	box(0,266,1000,14,"281f25")
	for i in 6:
		var y := 280+i*12
		box(0,y,1000,11,["664337","79503c","553939"][i%3])
		for j in 6:
			box(j*180+85*(i%2),y,2,11,"392a2b")
			box(j*180+19+40*(i%3),y+4,86,1,"a66b483e")
	shape([247,281,550,281,639,350,164,350],"8cadad21")
	shape([341,293,609,293,659,346,291,346],"45232a")
	shape([344,296,606,296,646,341,304,341],"964334")
	for j in [301,334]:
		line(345 if j<320 else 312,j,606 if j<320 else 638,j,"ce8457",2)
	for j in 8:
		var u := 361+j*32
		shape([u,318,u+12,309,u+24,318,u+12,327],"d48953")
		shape([u+5,318,u+12,313,u+19,318,u+12,323],"63312f")
	# Umbrella cabinet, stand and glazed door
	box(57,100,144,184,"211e28")
	box(65,111,125,163,"643e34")
	box(75,122,103,144,"342932")
	box(51,95,158,9,"9c6345")
	box(53,104,153,4,"543435")
	for i in 6:
		box(77+i*16,123,3,139,"4a3532")
	box(72,158,112,4,"c58651")
	for i in 6:
		box(82+i*13,132+i%3*4,10,26-i%3*4,["af5d3a","4e877c","c39156"][i%3])
		box(83+i*13,149,9,2,"edbd72")
	for x in [263,332]:
		box(x,234,6,56,"352427")
	box(254,243,94,9,"85533b")
	box(820,88,152,200,"281f27")
	box(830,97,132,182,"915039")
	for i in 7:
		box(834+i*18,102,16,174,"613a32")
	for y in [109,205,257]:
		box(832,y,122,9,"442c2b")
	box(860,129,70,55,"1d2b38")
	for x in [865,898]:
		for y in [134,159]:
			box(x,y,27,20,"547c87")
			line(x+18,y+2,x+10,y+18,"9ec3ba",1)
	dot(936,223,6,"e1af69")
	box(826,278,145,6,"c48952")
	# Hearth and stovepipe
	box(603,58,33,161,"25242d")
	box(632,58,4,149,"88604b")
	for y in [93,167]:
		box(599,y,41,7,"393039")
	for x in [586,661]:
		box(x,254,8,32,"211b25")
	box(579,206,100,69,"24212a")
	box(571,199,116,9,"8e5a42")
	box(589,219,79,45,"835345")
	box(593,222,71,38,"151a24")
	for i in 4:
		box(598+i*15,244+i%2*4,15,9,"9e633f")
		dot(602+i*15,249+i%2*4,3,"db935e")
	if w.lit:
		for i in 5:
			var x := 599+i*13
			shape([x,249,x+5,229+sin(time*9+i*2)*7,x+13,249],"ffb036")
		glow(628,243,126)
	elif w.wet:
		for x in [607,628,646]:
			dot(x,237,3.5,"70aec1")
			shape([x-3,236,x,230,x+3,236],"70aec1")
	for x in [93,737]:
		line(x,58,x,113,"231e25",3)
		box(x-12,107,24,8,"372526")
		box(x-9,114,18,27,"ffca73")
		box(x-12,140,24,6,"55312a")
		glow(x,127,121+sin(time*3)*3)
		box(x-4,116,8,20,"fff5b3")
	if w.crate:
		box(717,249,63,62,"2b2229")
		box(720,251,57,55,"8b5030")
		for x in [724,745,765]:
			box(x,252,5,54,"b97a45")
		line(721,254,774,302,"e3a160",6)
		line(775,254,721,302,"d79253",6)
		for h in [251,300]:
			box(717,h,62,7,"603829")
	# Border beams and rivets
	box(0,53,1000,16,"34272a")
	box(0,64,1000,2,"865345")
	for i in 15:
		dot(19+i*69,60,2,"be8257")


func umbrella(x: float, y: float, red: bool, scale_factor := 1.0) -> void:
	draw_set_transform(Vector2(x,y),-0.07,Vector2.ONE*scale_factor)
	var shadow := "922938" if red else "175375"
	var main := "ef5140" if red else "39a6ce"
	var light := "ff9b5b" if red else "9cdbe0"
	line(0,-90,0,-34,"ffc56e",4)
	draw_arc(Vector2(-7,-90),7,PI,TAU,15,Color("f7bd72"),4,true)
	shape([-18,-69,-12,-65,-6,-70,3,-65,10,-69,18,-65,0,-6],shadow)
	shape([-12,-65,-6,-70,2,-65,9,-68,0,-6],main)
	line(-9,-62,-2,-24,light,2)
	line(0,-7,0,0,"f1ac62",3)
	box(-9,-47,20,5,"54313c")
	box(-7,-46,14,2,"e7ac68")
	draw_set_transform(Vector2.ZERO)


func actor() -> void:
	var x: float = w.body.position.x
	var foot := sin(w.stride) if w.moving else 0.0
	var bob := absf(foot)*2.6 if w.moving else sin(time*2.7)*1.2
	var lean := accent*3.0
	draw_set_transform(Vector2(x,305),0,Vector2(1,0.2))
	dot(0,0,33,"1d1a26ac")
	draw_set_transform(Vector2(x,305),0,Vector2(w.facing if w.facing != 0 else 1.0,1))
	for side in [-1,1]:
		var dx: float = side*(8.0+foot*9.0)
		var dy: float = maxf(0.0,side*foot)*6
		line(side*8,-35,dx,-5-dy,"292837",11)
		line(dx-3,-4-dy,dx+8,-4-dy,"372026",8)
		line(dx-4,-1-dy,dx+9,-1-dy,"c3774d",2)
	var y := -53.0-bob
	shape([-16,y,-10,y-12,11,y-10,22,-27,-23,-27],"123438")
	shape([-14,y,-10,y-11,10,y-10,18,-30,-19,-30],"347471")
	line(6,y-6,9,-31,"71a08c",2)
	line(-18,-34,17,-34,"e6a452",2)
	line(-10,y,-13-foot*8,-33,"214b51",11)
	dot(-12-foot*8,-31,5,"cd7950")
	dot(-6+lean,y-25,21,"241e2b")
	dot(-20+lean,y-35,10,"261e2a")
	dot(3+lean,y-23,16,"df9363")
	dot(6+lean,y-25,14,"f4b679")
	shape([-16+lean,y-32,-1+lean,y-47,21+lean,y-34,5+lean,y-32,-4+lean,y-17,-11+lean,y-16],"322433")
	line(-12+lean,y-35,1+lean,y-41,"77504a",2)
	dot(-5+lean,y-21,4,"d8855c")
	if fmod(time,3.6)<3.47:
		dot(13+lean,y-25,2.1,"2e202b")
	else:
		line(10+lean,y-25,15+lean,y-25,"352132",2)
	line(11+lean,y-17,16+lean,y-18,"9b473a",1.5)
	line(-15,y-10,12,y-9,"bd4a2e",10)
	line(-15,y-12,12,y-11,"f79242",3)
	shape([-12,y-8,-29,y+6+sin(time*4)*2,-23,y+10,-5,y-7],"cc542e")
	line(8,y,17+foot*6+lean,-38-lean*2,"24605c",10)
	dot(18+foot*6+lean,-36-lean*2,5,"f0ac71")
	draw_set_transform(Vector2.ZERO)
	if w.returning and w.current.get("state") == "running":
		umbrella(x+24*w.facing,300,"red" in w.current.target,0.67)


func _draw() -> void:
	if not w:
		return
	room()
	for id in w.objects:
		if not w._seen(id):
			continue
		var x: float = w.objects[id].position.x
		if "umbrella" in w.objects[id].tags:
			if not (w.returning and w.current.get("state") == "running" and id == w.current.target):
				umbrella(x,289,"red" in w.objects[id].tags)
			if w.locked and "red" in w.objects[id].tags:
				draw_arc(Vector2(x+13,253),6,PI,TAU,12,Color("ffd690"),3,true)
				box(x+4,253,19,15,"f5bf59")
				dot(x+13,259,2,"492937")
		if id == w.focus or (w.current.get("state") in ["preview","running"] and w.current.target == id):
			var y := 177+sin(time*4)*3
			shape([x-8,y,x+8,y,x,y+8],"fff3b2")
			line(x-13,304,x+13,304,"ffe195",3)
	actor()
	if w.current.get("state") in ["camp","delivered"]:
		for i in 5:
			line(855,287+i*5,855,289+i*5,"ffcc76",2)
		var bx: float = w.body.position.x+22*w.facing if w.current.state == "camp" else 945.0
		var by: float = 264.0 if w.current.state == "camp" else 292.0
		for i in 3:
			line(bx-15,by+i*5,bx+15,by+i*5,"853f30",6)
			line(bx-14,by+i*5-2,bx+14,by+i*5-2,"e09c60",2)
			dot(bx+15,by+i*5,3,"f1bc79")
		line(bx+7,by-3,bx+7,by+12,"5c352d",2)
		if w.current.state == "camp":
			dot(bx-5*w.facing,by+8,5,"f0ac71")
	for i in w.inventory.size():
		umbrella(33+i*25,292,"red" in w.inventory[i],0.59)
