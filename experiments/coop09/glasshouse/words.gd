extends RefCounted

const L := preload("res://glasshouse/lesson.gd")
const J := preload("res://evidence/clue_journal.gd")
const LABELS := {
	"title": ["Glasshouse", "玻璃温室"],
	"subtitle": ["A co-op teaching scene", "双人协作教学"],
	"save": ["Save", "存档"], "saved": ["Saved", "已存"],
	"restore": ["Load", "读档"], "reset": ["Restart", "重开"],
	"language": ["中文", "English"],
	"share": ["Share hint", "传递线索"], "blind": ["Lift blind", "升起遮帘"],
	"lower": ["Lower blind", "放下遮帘"], "preview": ["Preview", "预览请求"],
	"confirm": ["Confirm both", "确认两人申请"], "stop": ["Stop", "叫停"],
	"permit": ["Revoke access", "收回权限"], "allow": ["Allow picking", "允许采摘"],
	"switch": ["Change fruit", "更换果实"], "target": ["Selected", "当前目标"],
	"complete": ["Basket full", "采摘完成"], "sound": ["Sound", "声音"],
	"mute": ["Mute", "静音"], "unmute": ["Unmute", "开启声音"],
	"picked": ["Picked", "已收获"], "mei": ["Mei", "小梅"], "jun": ["Jun", "阿钧"],
	"mandarin": ["Mandarin", "橘子"], "pear": ["Pear", "梨子"],
	"sight": ["Sight", "亲眼看见"], "hint": ["Mei’s hint", "小梅转述"],
	"blocked": ["No sight", "看不见"], "revoked": ["Access off", "无权限"],
	"empty": ["Clear", "已采完"],
}


static func text(key: String, zh: bool) -> String:
	return LABELS[key][int(zh)]


static func fruit(index: int, zh: bool) -> String:
	return text(L.IDS[index], zh)


static func person(actor: int, zh: bool) -> String:
	return text(L.PEOPLE[actor], zh)


static func badge(g: L, actor: int) -> Array:
	var zh := g.chinese
	var fruit_name := fruit(g.selected, zh)
	var is_visible := g.sees(actor)
	var age_ticks := -1
	var kind := "blocked"
	var line := "遮帘挡住了种植台。" if zh else "The blind hides the bench."
	if g.raised:
		line = "我看不到种植台。" if zh else "I can’t see the bench."
	if not g.permitted:
		kind = "revoked"
		line = "暂时不能采摘。" if zh else "Picking is on hold."
	elif g.picked == 3:
		kind = "empty"
		line = "两枚果实都收好了。" if zh else "Both fruits are safely in."
	elif g.moving_blind:
		line = "等遮帘停下再看。" if zh else "Waiting for a clear view."
	elif is_visible:
		kind = "sight"
		age_ticks = g.tick - g.frames[actor].tick
		line = "我看见%s了。" % fruit_name if zh else "I can see the %s." % fruit_name.to_lower()
		if g.preview:
			line = "申请采摘%s。" % fruit_name if zh else "Ready to pick the %s." % fruit_name.to_lower()
		elif g.winner:
			if g.winner == actor:
				line = "我的吊篮出发了。" if zh else "My basket is on its way."
			else:
				line = "我把机会让给%s。" % person(g.winner, zh) if zh else "I’ll wait for %s." % person(g.winner, zh)
	else:
		var clue := g.latest_clue(actor)
		if clue.get("origin") == J.HINT:
			kind = "hint"
			age_ticks = clue.age
			line = "小梅说她东边有果实。" if zh else "Mei saw fruit to her east."
		elif clue.get("origin") == J.SOUND:
			kind = "sound"
			age_ticks = clue.age
			line = "西边传来沙沙声。" if zh else "A rustle to the west."
	var source := text(kind, zh)
	if age_ticks >= 0:
		source += ("   %.1f 秒前" if zh else "   %.1f s ago") % (float(age_ticks) / Engine.physics_ticks_per_second)
	return [kind, source, line]


static func guide(g: L) -> Array:
	var zh := g.chinese
	var item := fruit(g.selected, zh)
	var other := item.to_lower()
	if g.moving_blind:
		return ["遮帘正在移动", "停稳后，两人会重新查看种植台。"] if zh else \
			["Moving the blind", "Both stewards will look again when it stops."]
	if g.reason == "damaged":
		return ["存档未通过检查", "本次申请已撤销，温室保持原样。"] if zh else \
			["Checkpoint rejected", "The request was withdrawn. The greenhouse is unchanged."]
	if g.picked == 3:
		return ["两枚果实都收好了", "每枚只采一次。重开温室，试试在吊篮出发后叫停。"] if zh else \
			["Both fruits gathered", "Each was picked once. Restart and try stopping a basket in motion."]
	if not g.permitted:
		return ["采摘权限已收回", "旧申请全部失效。重新允许采摘后，还要重新预览和确认。"] if zh else \
			["Picking is paused", "All approvals were cleared. Restore access and preview a fresh request."]
	if g.winner:
		var who := person(g.winner, zh)
		return ["%s的吊篮正在靠近%s" % [who,item], "两人同时申请，只有一人获准采摘。现在可以叫停、换目标或收回权限。"] if zh else \
			["%s’s basket is moving" % who, "Two requests, one basket. Stop it, switch fruit or revoke access before it arrives."]
	if g.preview:
		return ["确认两人都申请采摘%s？" % item, "两位看护都看清了目标。确认后，两人同时申请，只有一个吊篮会出发。"] if zh else \
			["Let both try for the %s?" % other, "Mei and Jun can see it. Confirm both requests to send just one basket."]
	match g.reason:
		"start":
			return ["阿钧能凭声音采摘吗？", "小梅可以告诉他大致方位。让阿钧自己看清果实，还得升起遮帘。"] if zh else \
				["Can Jun pick by ear?", "Share a hint with Jun, then lift the blind so he can see for himself."]
		"shared":
			var hint := g.latest_clue(2)
			if hint.get("origin") != J.HINT:
				return ["线索已过期", "可以再次观察并传话，或直接升起遮帘。"] if zh else \
					["The hint has faded", "Share a fresh observation or lift the blind."]
			var delay: float = (hint.received_tick-hint.observed_tick) / float(Engine.physics_ticks_per_second)
			return ["阿钧知道该往哪边看了", "小梅看见果实 %.1f 秒后才告诉他。升起遮帘，让阿钧亲眼确认。" % delay] if zh else \
				["Jun has a lead", "Mei told him %.1f s after she saw fruit. Lift the blind so Jun can check." % delay]
		"stopped":
			return ["已叫停，果实还在枝头", "先前的确认已作废。想再试一次，请重新预览。"] if zh else \
				["Stopped in time", "The fruit is still on the branch. A new attempt needs a fresh preview."]
		"switched":
			return ["目标已换成%s" % item, "旧的确认已清除。两人都能看见新目标后，再预览请求。"] if zh else \
				["Now aiming for the %s" % other, "Changing fruit clears any earlier approval. Check both views before previewing."]
		"picked":
			return ["%s采到了%s" % [person(g.last_actor, zh), fruit(g.last_fruit, zh)], "只收获了一枚。下一枚果实需要重新确认。"] if zh else \
				["%s picked the %s" % [person(g.last_actor, zh), fruit(g.last_fruit, zh).to_lower()],
				"One fruit gathered. The other fruit needs a new request."]
		"restored":
			return ["温室已恢复", "保留存档时的果实和线索。旧吊篮已停下，采摘需要重新确认。"] if zh else \
				["Checkpoint restored", "Fruit and clues are back. No basket or approval carried over."]
		"expired", "stale":
			return ["这次确认已失效", "先检查遮帘和权限，再预览新的申请。"] if zh else \
				["That preview has expired", "Check the blind and picking access before trying again."]
	if not g.raised:
		return ["遮帘挡住了阿钧的视线", "可以传递线索，但还要重新看清目标才能采摘。"] if zh else \
			["Jun’s view is blocked", "A hint can help him look. Lift the blind before picking."]
	return ["两人都看清了%s" % item, "预览两人的采摘请求。此时可以换目标，还没有人动手。"] if zh else \
		["Both can see the %s" % other, "Preview the two requests. You can still switch fruit before either basket moves."]
