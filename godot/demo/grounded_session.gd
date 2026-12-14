extends "res://demo/scoped_session.gd"
## Revoke the UI receipt before parsing the replacement. A clarification can
## keep the offer, but it can never keep a previously clickable target.
const Grounded := preload("res://addons/gamecue_ai/grounded.gd")


func _init() -> void:
	super()
	planner = Grounded.new()


func _context(choosing: bool) -> Dictionary:
	var ctx := super._context(choosing)
	if planner is Grounded:
		# Whether this turn answered an offer is input provenance. The change
		# from clarification to preview does not alter the original question.
		ctx.offered = w.current.get("state") == "clarify" and w.current.get("verb") == "bring"
		if w.current.get("state") == "preview" and w.current.get("token") == _proof_view.get("token", ""):
			ctx.offered = _proof_view.context.get("offered", false)
		ctx.effort_frame = "blocked" if w.locked or w.crate else "distance"
		for action in ctx.actions:
			action.role = "go" if action.id == "exit" else ("warm" if action.id == "wood" else "")
	return ctx


func _speaker_fact(s: String) -> bool:
	if not planner is Grounded:
		return super._speaker_fact(s)
	var fact: String = trace.get("fact", "")
	if fact != "" and talk._facts.has(fact):
		_fact(fact)
		if fact == "forecast" and not Match._any(s, ["明天", "明早", "明儿", "明日", "tomorrow"]):
			answer = "It's raining here. The ferry forecast says it should clear by morning." if w.en else "这儿还在下雨。渡口的预报说明早会停。"
		return true
	# An unknown question cannot fall through to an older action resolver.
	var response := talk.turn(s, "room", false)
	if response.route == "unrelated":
		_show(response)
	elif response.route == "cancel":
		w.cancel()
		source = "cancel"
	else:
		_explain()
	return true


## A release event must belong to the exact preview the player pressed.
func can_confirm_token(ticket: String) -> bool:
	return not ticket.is_empty() and w.current.get("token") == ticket and can_confirm()


## Revoke as soon as editing starts, even if the player clears the input.
## The room can keep the question, never the old target or consent.
func interrupt() -> void:
	clear()
	if w.current.get("state") not in ["preview", "running", "thinking"]:
		return
	var offered: bool = w.current.get("verb") == "bring"
	w.cancel()
	if offered and _context(true).targets.size() > 1:
		w.focus = ""
		await w.ask("Bring an umbrella")


func ask(text: String, client: Node = null) -> void:
	if not planner is Grounded:
		await super.ask(text, client)
		return
	if w.current.get("state") in ["preview", "running", "thinking"]:
		await interrupt()
	await super.ask(text, client)
	if trace.get("input") != text:
		return
	if trace.reason == "unsupported_verb":
		answer = "I can't perform that action here." if w.en else "这里做不了这个动作。"
	elif trace.reason == "route_blocked":
		answer = "The path may be blocked. Which umbrella should I try?" if w.en else "有一边可能走不通，你想让我试哪把？"
