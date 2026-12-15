extends "lantern_ink.gd"
## Ling's silhouette, expression, sleeves and articulated right index. All pose data is local.

signal shown(revision: int, weight: float)

const EDGE := "34232c"
const HAIR := "36262e"
const SKIN := "ffca97"
const SHADE := "d87a60"
const IVORY := "f7e6bb"
const TEAL := "23625f"
const DARK := "12424b"
const RED := "b6372f"
const GOLD := "f4bc58"

var seconds := 0.0
var weight := 0.0
var speaking := false
var mood := ""
var revision := 0


func _draw() -> void:
	var breath := sin(seconds * 1.93)
	var nod := sin(seconds * 8.1) if speaking else 0.0
	var head_lift := weight * 4.5
	_air()
	oval(485, 553, 244, 24, "3019248a")
	oval(448, 564, 157, 11, "34233050")
	draw_set_transform(Vector2(0, 1.95 * breath))
	_coat()
	_resting_arm()
	draw_set_transform(Vector2(502 + 2.0 * breath, 243 + 2.3 * breath + 1.8 * nod - head_lift),
		0.032 + 0.012 * breath - weight * 0.043)
	_head()
	draw_set_transform(Vector2.ZERO)
	_pointing_arm()
	draw_set_transform(Vector2.ZERO)
	if weight > 0.024:
		shown.emit(revision, weight)


func _air() -> void:
	for i in 38:
		var x := 50.0 + fmod(i * 137.0, 715.0)
		var y := 61 + fmod(i * 107.0 + seconds * (71 + i % 4 * 18), 353.0)
		pen(x, y, x - 3.7, y + 19, "d6f3e742", 1.2)
	for i in 3:
		var s := seconds + i * 2.5
		var p := Vector2(89 + i * 14, 503)
		for j in range(1, 21):
			var end := Vector2(89 + i * 14 + sin(j * 0.37 + s) * j * 0.54, 503 - j * 3.6)
			draw_line(p, end, Color(1.0, 0.97, 0.8, (21 - j) * 0.011), 2.6, true)
			p = end


func _coat() -> void:
	# Loose hair behind the collar, with rim light from the window.
	path("375 209 C 338 285 385 302 348 364 C 391 411 438 398 475 378 613 388 C 691 365 662 291 623 218", HAIR, EDGE, 4)
	path("392 194 C 344 291 390 312 358 362 C 390 345 365 291 392 194", "854832")
	path("322 551 C 308 484 296 430 354 395 C 390 371 431 366 449 347 547 340 C 582 369 632 370 661 402 C 699 437 687 510 683 545 C 571 557 443 560 322 551",
		TEAL, EDGE, 5)
	path("331 539 C 329 464 335 429 391 385 424 371 C 360 426 399 478 411 545", DARK)
	path("549 550 C 589 497 601 404 572 362 608 375 C 620 414 635 468 658 543", "175155")
	path("344 420 C 370 392 409 376 443 366 C 402 394 370 425 361 467", "4d8880")
	path("426 368 C 459 355 460 331 457 297 545 300 C 543 342 549 350 572 369 496 455", SKIN, EDGE, 3)
	path("455 323 545 319 548 356 C 510 379 474 373 447 351", SHADE)
	path("430 354 C 439 374 476 390 506 407 530 430 483 446 397 379", IVORY, EDGE, 3)
	path("557 352 C 517 396 480 402 445 483 487 484 594 377", IVORY, EDGE, 3)
	path("603 377 C 530 415 487 473 455 555 422 557 C 466 459 524 391 574 359", DARK, EDGE, 3)
	path("583 371 C 523 406 467 485 436 553", "", "deb15f", 4)
	path("397 373 C 412 403 452 423 471 433 457 453 C 427 441 392 424 375 392", DARK, EDGE, 3)
	path("382 391 C 411 422 438 431 463 444", "", "e3b668", 3)
	for j in 2:
		var x := 503 - j * 33
		var y := 470 + j * 51
		pen(x - 10, y - 3, x + 50, y, "1c383e", 7)
		pen(x - 10, y - 4, x + 50, y - 1, "bd914c", 3)
		dot(x + 24, y - 2, 6, "eeba68")
		dot(x + 23, y - 3, 2.5, "fff0b8")
	path("366 436 C 357 469 359 512 381 537", "", "113747", 3)
	path("609 415 C 638 462 592 508 606 539", "", "113747", 3)
	for j in 4:
		var p := Vector2(399 + j * 9, 464 + j * 7)
		diamond(p.x, p.y, 3.4, "e4b362")


func _resting_arm() -> void:
	path("638 397 C 691 379 719 449 743 498 C 762 537 731 560 710 560 619 529 C 616 506 640 492 627 454", "286864", EDGE, 4)
	path("656 398 C 701 408 718 456 738 506 C 697 468 706 426 656 398", "49847a")
	path("643 434 C 663 474 659 481 687 491 C 662 491 646 504 628 511", DARK)
	path("663 496 C 703 481 724 506 738 509", "", "123a43", 4)
	path("664 485 C 687 491 699 522 688 557 649 559 620 497", IVORY, EDGE, 3)
	path("657 495 C 679 514 679 535 677 555", "", "ba8656", 3)
	path("654 505 C 685 507 695 556 668 561 603 571 C 592 569 592 564 596 558 C 582 560 581 555 583 549 C 570 547 578 538 590 533 613 518",
		SKIN, EDGE, 3)
	path("617 524 C 627 518 655 513 672 528 C 674 501 649 499 617 524", "ffe0ac")
	path("592 558 C 604 554 611 550 617 546", "", SHADE, 2.2)
	path("584 548 C 595 545 602 540 608 536", "", SHADE, 2.2)
	path("614 568 C 635 558 649 560 665 558", "", SHADE, 2.6)
	path("674 552 C 700 574 740 560 748 524 C 729 554 696 555 674 552", DARK)


func _head() -> void:
	# Side knot and two enamel pins.
	oval(108, -113, 64, 54, EDGE, -0.45)
	oval(113, -117, 55, 48, "533035", -0.35)
	path("93 -68 C 121 -64 157 -94 160 -122 C 170 -113 165 -63 103 -57", HAIR)
	path("84 -129 C 102 -168 147 -157 158 -127 C 140 -144 118 -152 84 -129", "905039")
	pen(73, -65, 182, -150, EDGE, 9)
	pen(73, -65, 182, -150, GOLD, 5)
	dot(179, -149, 10, "9f3833")
	dot(177, -152, 4, "f89550")
	pen(77, -81, 165, -172, EDGE, 7)
	pen(77, -81, 165, -172, "ffcf72", 3.5)
	dot(165, -173, 6, GOLD)
	path("-119 34 C -161 -47 -122 -143 -54 -159 C 55 -191 147 -125 135 -14 108 63 -57 94",
		HAIR, EDGE, 5)
	oval(-102, 26, 21, 31, SHADE, -0.35)
	oval(105, 25, 23, 31, SHADE, 0.3)
	path("99 29 C 111 5 123 11 114 35", "", "a55245", 3)
	path("-99 -37 C -92 -99 -32 -128 60 -99 C 93 -68 111 -40 99 26 C 91 77 57 108 6 123 C -10 129 -28 118 -49 103 C -86 76 -102 51 -101 8",
		SKIN, EDGE, 3.2)
	path("-101 -8 C -93 10 -94 74 -48 104 C -79 69 -83 23 -80 -15", "ffe6ad")
	path("83 -51 C 92 -11 91 50 75 70 C 55 96 30 112 4 122 C 74 106 103 48 100 -10", "ed9a74")
	path("-94 -19 C -71 -3 -26 -33 -18 -50 C 2 -35 26 -22 51 -25 C 34 -29 25 -45 21 -52 C 53 -36 64 -4 89 9 94 -42 55 -99 -55 -100", "e7976c")
	# Cheek color and freckles.
	for side in [-1, 1]:
		oval(63 * side, 44, 24, 10, "ec866867", -side * 0.16)
		dot(58 * side, 41, 1.8, "bb6555")
		dot(66 * side, 38, 1.4, "bb6555")
		dot(73 * side, 44, 1.4, "bb6555")
		pen(70 * side, 50, 73 * side, 45, "d77960", 1.1)
		pen(65 * side, 50, 68 * side, 45, "d77960", 1.1)
	var blink := clampf(absf(fmod(seconds + 0.53, 4.05) - 2.1) * 10.0, 0.0, 1.0)
	# Look up as the emphasized word lands. A blink can finish on the return.
	blink = maxf(blink, smoothstep(0.04, 0.34, weight))
	_eye(-48, 12, blink, -1)
	_eye(46, 12, blink, 1)
	path("-3 28 C -6 35 -12 39 -8 44 -1 47", "", "bc624f", 2.3)
	pen(1, 43, 7, 40, "ffe3ae", 2.5)
	_mouth()
	# Copper rims sit behind the two forward locks.
	for side in [-1, 1]:
		var c := Vector2(side * 47, 19)
		draw_arc(c, 35, 0, TAU, 62, Color("7c4a34"), 3.25, true)
		draw_arc(c, 35, 0.32, 2.42, 28, Color("ffe09d"), 2.1, true)
		pen(83 * side, 11, 105 * side, 3, "6d402e", 4)
	path("-13 13 C -6 9 5 9 12 13", "", "75412f", 3.5)
	_hair()
	var swing := 2.0 * sin(seconds * 3.1) + 4.0 * weight
	pen(111, 52, 111 + swing, 78, "efa653", 2)
	dot(111, 51, 5, GOLD)
	diamond(111 + swing, 81, 9, "7e2e2d")
	diamond(111 + swing, 80, 6, "f2b34f")
	pen(111 + swing, 87, 110 + swing * 1.45, 100, "c64132", 4.0)


func _eye(x: float, y: float, opened: float, side: float) -> void:
	var lift := (6.0 if mood == "excited" else 3.5) * weight
	var height := (10.6 + 1.8 * weight) * opened * (0.87 if mood == "quiet" and speaking else 1.0)
	var pupil := -2.6 if not speaking else 0.9
	if opened > 0.18:
		oval(x, y + 2, 19, height, "ffefda")
		oval(x + pupil, y + 1.7, 9, height + 0.8, EDGE)
		oval(x + pupil, y + height * 0.57, 6.8, height * 0.53, "84512e")
		oval(x + pupil, y, 5.1, height * 0.74, "28232b")
		dot(x + pupil - 3, y - 2 * opened, 2.8 * opened, "fff4d4")
		dot(x + pupil + 4, y + 4.2 * opened, 1.4 * opened, "eeb057")
	var pts := PackedVector2Array()
	for i in 17:
		var k := i / 16.0
		pts.append(Vector2(x + side * lerpf(-19.0, 22.0, k),
			y + 5.0 - 4.0 * k - (height + 1.3) * sin(PI * k)))
	draw_polyline(pts, Color(EDGE), 3.9, true)
	pen(x + 17 * side, y - 1, x + 26 * side, y - 4, EDGE, 2.8)
	var h := y - 34 - lift
	brush([x - 17 * side, h + 2, x + 3 * side, h - 5, x + 21 * side, h,
		x + 4 * side, h + 1, x - 16 * side, h + 7], "5c352e")


func _mouth() -> void:
	var gap := (1.0 + sin(seconds * 22.3) * 0.48 + sin(seconds * 14.2) * 0.37) if speaking else 0.0
	if mood == "quiet" and speaking:
		oval(-3, 72, 7, 3 + gap * 3, "843c3a")
	elif gap > 0.25:
		oval(-2, 71, 17 + gap * 2.5, 3 + gap * 4, "713435")
		oval(-2, 72 + gap * 2, 10, gap * 1.8, "df7866")
		pen(-13, 70 - gap * 2.5, 10, 70 - gap * 2.5, "ffe8c1", 2.7)
	else:
		path("-22 67 C -13 74 6 76 19 65", "", "8c4136", 3.2)
		pen(-7, 79, 4, 79, "ea9873", 2.5)


func _hair() -> void:
	path("-127 12 C -144 -52 -122 -152 -39 -158 C 58 -190 134 -105 131 -41 C 132 6 95 0 97 52 C 68 24 93 -62 22 -84 C -7 -68 -24 -19 -106 -10 C -99 26 -93 50 -106 72 C -107 34 -123 32 -127 12",
		HAIR, EDGE, 3.5)
	path("-120 2 C -147 -93 -64 -177 30 -142 C -43 -131 -33 -65 -106 -35 C -97 -62 -76 -87 -45 -114 C -90 -101 -116 -41 -120 2", "653733")
	path("-125 -41 C -119 -104 -77 -141 -32 -150 C -79 -130 -112 -83 -125 -41", "ba6039")
	path("-102 -62 C -75 -109 -53 -124 -31 -125 C -52 -105 -77 -85 -102 -62", "93513a")
	path("-89 -25 C -25 -39 -16 -96 8 -106 C -11 -72 -29 -10 -89 -25", "4a2b32")
	path("-40 -47 C -19 -64 -7 -84 3 -99 C -6 -71 -20 -52 -40 -47", "804234")
	path("5 -116 C 64 -127 64 -62 98 -32 C 64 -41 36 -77 5 -116", "583137")
	path("11 -127 C 59 -147 111 -79 106 -49 C 94 -85 59 -120 11 -127", "905039")
	path("-135 1 C -141 42 -113 83 -134 111 C -106 101 -123 55 -113 33", HAIR)
	path("124 -10 C 118 32 108 62 135 86 C 110 74 99 56 108 21", HAIR)
	path("12 -95 C 13 -68 34 -38 54 -33 C 24 -30 1 -62 1 -74", HAIR)
	path("131 -33 C 148 -1 130 47 154 60", "", "472c30", 3)
	for j in 5:
		var t := j * TAU / 5.0
		oval(106 + 10 * cos(t), -57 + 10 * sin(t), 12, 7, "c34630", t)
	dot(106, -57, 8, "f3ab48")
	dot(104, -60, 4, "ffe498")


func _pointing_arm() -> void:
	path("355 397 C 321 401 301 430 279 496 C 268 537 284 564 318 570 375 553 387 465",
		TEAL, EDGE, 4)
	path("352 403 C 314 414 308 450 290 490 C 327 452 330 453 352 403", "508a76")
	path("349 454 C 333 500 300 485 276 529 C 307 509 340 514 359 545", DARK)
	path("283 499 C 299 490 311 492 335 513", "", "193f45", 3)
	var lift := minf(weight / 0.82, 1.0)
	var angle := lerpf(-0.10, -1.97, lift)
	var elbow := Vector2(314, 541)
	var wrist := elbow + Vector2(144, 0).rotated(angle)
	draw_set_transform(elbow, angle)
	path("-25 -13 C -36 26 -1 45 45 40 134 27 138 -29 52 -43 C 28 -51 -12 -41 -25 -13",
		TEAL, EDGE, 4)
	path("-19 11 C -9 50 52 38 112 29 117 11 C 52 17 11 27 -19 11", DARK)
	path("2 -31 C 27 -46 53 -37 100 -29 C 67 -23 37 -26 2 -31", "548b78")
	path("42 -36 C 52 -8 45 1 43 15", "", DARK, 3)
	path("70 -34 C 82 -13 67 0 58 13", "", DARK, 3)
	path("100 -36 136 -29 136 30 101 36 C 90 19 93 -21 100 -36", IVORY, EDGE, 3)
	pen(106, -31, 107, 32, "b78352", 2.8)
	pen(112, -31, 113, 32, "b78352", 1.4)
	draw_set_transform(wrist, angle + PI / 2 + 0.19 * lift)
	_hand(clampf((weight - 0.025) / 0.61, 0, 1))


func _hand(lift: float) -> void:
	# Palm and three flexed fingers stay attached to the sleeve. The index straightens
	# from the knuckle through the two distal joints after the wrist begins to rotate.
	path("-17 15 -21 -7 C -29 -23 -26 -41 -12 -55 14 -58 C 28 -52 29 -29 23 -14 18 15", SKIN, EDGE, 3)
	path("-17 14 -22 -8 -25 -20 C -14 0 7 1 16 -8 15 14", SHADE)
	var root := Vector2(13, -49)
	var joints := PackedVector2Array([root])
	for j in 3:
		var turn := lerpf([-0.16, -1.78, -2.64][j], [-0.05, 0.025, 0.11][j], lift)
		root += Vector2(0, -[23.0, 18.0, 15.0][j]).rotated(turn)
		joints.append(root)
	for layer in 2:
		var color := EDGE if layer == 0 else SKIN
		var radius := 10.4 if layer == 0 else 7.7
		for j in 3:
			var thickness := radius - j * 0.55
			draw_line(joints[j], joints[j + 1], Color(color), thickness * 2.0, true)
			draw_circle(joints[j + 1], thickness, Color(color), true, -1, true)
		draw_circle(joints[0], radius, Color(color), true, -1, true)
	pen(joints[1].x - 3, joints[1].y, joints[1].x + 3, joints[1].y + 1, "df9067", 1.5)
	dot(root.x - 1, root.y, 3.4, "ffe3bd")
	path("-21 -15 C -27 -22 -21 -49 -14 -60 C -12 -68 1 -66 4 -58 7 -37 9 -25", SKIN, EDGE, 2.6)
	path("-12 -29 -13 -58 C -11 -70 1 -71 4 -59 6 -33 C 6 -22 -9 -21 -12 -29", SKIN, EDGE, 2.5)
	path("-25 -28 -23 -50 C -21 -60 -12 -58 -10 -49 -8 -30 C -10 -19 -21 -19 -25 -28", SKIN, EDGE, 2.5)
	path("-31 -21 -32 -39 C -30 -50 -22 -50 -20 -40 -18 -24 C -18 -12 -27 -13 -31 -21", SKIN, EDGE, 2.5)
	path("20 -7 C 35 -22 36 -36 21 -44 6 -51 C -6 -59 -10 -45 -1 -39 10 -31 2 -20", SKIN, EDGE, 2.8)
	path("3 -17 C -4 -7 -12 -8 -18 -13", "", "bc6551", 2)
	pen(-8, -43, -6, -32, "eda678", 1.8)
