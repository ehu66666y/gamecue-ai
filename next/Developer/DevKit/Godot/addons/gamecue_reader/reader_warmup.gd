extends RefCounted
## Optional loading-time exercise. Only local synthetic observations and a disposable ledger.
const Reader := preload("speech_reader.gd")
const Dialogue := preload("dialogue_port.gd")


static func run(shared_head: Reader.Head) -> bool:
	var reader := Reader.new(shared_head)
	if not reader.configure({"mark":["mark","标记"]}):
		return false
	var terms := Reader.Glossary.new()
	if not terms.load_nouns(["tile","tile tray","pebble","瓷片","瓷片盘","卵石"]):
		return false
	reader.set_glossary(terms)
	var frame := {"actor":"rehearsal","revision":1,"items":[
		{"id":"tile","generation":1,"label":"tile","names":["瓷片"],"verbs":["mark"],"tags":[],"distance":1.0,"alignment":0.6},
		{"id":"pebble","generation":1,"label":"pebble","names":["卵石"],"verbs":["mark"],"tags":[],"distance":2.0,"alignment":0.7}
	]}
	var phrases := ["Mark the tile.","标记卵石。","Mark the tile tray.","取消。","Mark the one closest to you.",
			"Is it normal to mark a tile?","先别标记瓷片。","The pebble, please."]
	for i in phrases.size():
		reader.ask(phrases[i],frame,i+1,"mark" if i == phrases.size()-1 else "")
		reader.invalidate()
	var port := Dialogue.new(reader,frame.actor,func(): return frame,func(_op): return "",func(_op): return false)
	var prior := port.ask("Mark the tile.",10)
	port.confirm(prior,11)
	var next := port.ask("Actually, mark the pebble.",12)
	port.confirm(next,13)
	port.ask("标记它。",14)
	port.ask("标记瓷片，不对，标记卵石。",15)
	port.ask("Cancel that.",16)
	port.stop()
	shared_head.scores("\ue003wait, please \ue000 it instead",true,true,false,true)
	port.ask("Mark the tile.",17)
	port.ask("Wait, please mark it instead.",18)
	port.stop()
	return true
