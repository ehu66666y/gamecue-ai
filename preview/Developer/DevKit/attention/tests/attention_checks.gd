extends SceneTree

const Attention := preload("res://addons/gamecue_reader/coop/evidence/attention.gd")
const Journal := Attention.Journal
var checks := 0
var failures := 0


func expect(value: bool) -> void:
	if not value:
		if failures < 3:
			push_error("attention check %d" % checks)
		failures += 1
	checks += 1


func exercise(c: int, d: int, s: int) -> String:
	var other := 1+d%4
	var second := (c+5)%16
	var space := Journal.Session.new(12)
	var a := Attention.new(4,1,1,space)
	var b := Attention.new(4,2,1,space)
	var z := Attention.new(4,3,1,space)
	var foreign := Attention.new(4,2,1,Journal.Session.new(12))
	var seen := a.observe(10,12,s,d,c)
	expect(seen == 1 and foreign.tell(a,seen,12) == 0)
	var hint := b.tell(a,seen,12)
	expect((hint != 0) == (s == Journal.SIGHT))
	expect(z.tell(b,hint,12) == 0)
	if s == Journal.SOUND:
		expect(b.read(c,12).is_empty())
		hint=b.observe(12,10,s,d,c)
	var shown := b.read(c,12)
	expect(shown.direction == d and shown.response == ("look" if s == 1 else "listen"))
	expect(shown.observed_at == (10 if s == 1 else 12) and shown.received_at == 12 and shown.expires == 22)
	expect(not a.current(shown,12) and not foreign.current(shown,12))
	var unrelated := b.observe(13,40,Journal.SOUND,other,second)
	var keep := b.read(second,13)
	expect(unrelated != 0 and b.current(shown,13))
	var msg := a.retract(seen,14)
	expect(not msg.is_empty() and a.read(c,14).is_empty() and z.tell(a,seen,14) == 0)
	expect(b.current(shown,14) and not b.notify_retraction(msg,13))
	for k in 18:
		expect(a.observe(14,9,Journal.SIGHT,other,c) != 0)
	var recalled := b.notify_retraction(msg,15)
	expect(recalled == (s == 1))
	expect(not b.notify_retraction(msg,15) and not foreign.notify_retraction(msg,15))
	if s == 2:
		expect(not b.retract(hint,15).is_empty())
	expect(not b.current(shown,15) and b.read(c,15).is_empty() and b.current(keep,15))
	expect(b.observe(16,4,Journal.SIGHT,d,c) != 0)
	var first := b.read(c,16)
	expect(b.current(first,16) and b.observe(16,1,Journal.SIGHT,other,c) != 0)
	var tie := b.read(c,16)
	expect(tie.response == "ask" and tie.direction == 0 and not b.current(tie,16))
	expect(not b.current(first,16) and not b.current(first,17))
	var fresh := b.read(c,17)
	expect(fresh.direction == d and b.current(fresh,17))
	expect(not b.current(fresh,16) and b.current(fresh,19) and not b.current(fresh,20))
	expect(b.current(keep,20) and b.observe(20,1,Journal.SOUND,d,c) != 0)
	var low := b.read(c,20)
	expect(b.observe(20,1,Journal.SIGHT,other,c) != 0)
	expect(b.read(c,20).direction == other and not b.current(low,20) and b.read(c,21).is_empty())
	for i in 16:
		expect(b.observe(21,3,Journal.SIGHT,other,c) != 0)
	expect(not b.current(keep,21) and not b.current(shown,22))
	expect(b.read(-1,22).is_empty() and b.read(c,24).is_empty())
	return "%d,%d,%d,%s,%d,%d,%d" % [c,d,s,tie.response,int(recalled),int(b.current(first,24)),int(b.read(c,24).is_empty())]


func _init() -> void:
	var file := FileAccess.open(OS.get_cmdline_user_args()[0],FileAccess.WRITE)
	if not file:
		quit(2)
		return
	file.store_line("category,direction,source,tied,recall,replay,expired")
	for c in 16:
		for d in range(1,5):
			for s in range(1,3):
				file.store_line(exercise(c,d,s))
	file.close()
	if not failures:
		print("ATTENTION_OK 128 ",checks)
	quit(1 if failures else 0)
