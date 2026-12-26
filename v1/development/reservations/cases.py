"""Two actors, one world. Only the steps (never expectations) enter either probe."""

A, B = "owner", "partner"
MARK = {"a": "Mark the tinspool.", "b": "Mark the rusktray.", "c": "Mark the mintwheel."}
ALIAS = {"a": "Mark the pinkspool.", "b": "Mark the raincase."}


def step(op, tick, expected, *events, actor=A, slot="original", value=""):
    return [op, str(tick), actor, slot, value], [expected, *events]


def ask(tick, target, slot="original", *, text="", actor=A):
    return step("ask", tick, "preview/mark/" + target, actor=actor, slot=slot,
                value=text or MARK[target])


def confirm(tick, slot="original", *, actor=A, hook="", events=()):
    return step("confirm", tick, "yes", *events, actor=actor, slot=slot, value=hook)


def settle(tick, slot, target, *, actor=A, hook="", events=()):
    return step("settle", tick, "yes", *events, f"write/{actor}/mark/{target}/1",
                actor=actor, slot=slot, value=hook)


def finish(tick, slot, target, *, actor=A):
    return [confirm(tick, slot, actor=actor), settle(tick + 1, slot, target, actor=actor),
            step("settle", tick + 1, "no", actor=actor, slot=slot)]


def cases():
    plans, answers = {}, {}

    def add(name, steps, *, window=180, ttl=300, shared=False):
        if name in plans:
            raise ValueError(name)
        plans[name] = dict(window=window, ttl=ttl, shared=shared, steps=[s for s, _ in steps])
        answers[name] = [expected for _, expected in steps]

    # Identical display labels, distinct names and IDs. Start on either side to
    # catch a resolver that always picks the first matching object in the frame.
    for mode, first, second in (("previous", "a", "b"), ("spoken", "b", "a"),
                                ("first", "b", "a")):
        lead = [ask(1, first, text=ALIAS[first]), confirm(1),
                ask(2, second, "edit", text=ALIAS[second])]
        if mode == "first":
            lead.append(ask(3, "c", "third"))
        back = (ask(4, first, "back", text="Go back to the previous one.") if mode == "spoken"
                else step(mode, 4, "preview/mark/" + first, slot="back"))
        add("shared-label-" + mode, [
            *lead, back, step("confirm", 4, "no"), step("settle", 4, "no"),
            *finish(5, "back", first),
        ], shared=True)
    for change in ("respawn", "swap-aliases"):
        add("shared-label-" + change, [
            ask(1, "a", text=ALIAS["a"]), ask(2, "b", "edit", text=ALIAS["b"]),
            step(change, 3, "ok"), step("previous", 4, "clarify", slot="back"),
            step("state", 4, "idle"), step("confirm", 5, "no", slot="back"),
            step("settle", 6, "no", slot="back"),
        ], shared=True)

    # The first offer or preview starts the window. Verify contention up to
    # the last tick. At expiry, let B reserve before querying A in any way.
    for name, window, ttl, lead, target, slot in (
        ("default", 180, 300, [ask(1, "a")], "a", "original"),
        ("window", 5, 300, [ask(1, "a")], "a", "original"),
        ("ttl", 180, 5, [ask(1, "a")], "a", "original"),
        ("offer", 5, 300, [step("offer", 1, "yes", "read"),
                            ask(3, "a", text="The tinspool, please.")], "a", "original"),
        ("edit", 5, 300, [ask(1, "a"), ask(2, "b", "edit")], "b", "edit"),
        ("history", 5, 300, [ask(1, "a"), ask(2, "b", "edit"),
                             step("previous", 3, "preview/mark/a", slot="back")], "a", "back"),
    ):
        end = 1 + min(window, ttl)
        add("expiry-" + name, [
            *lead, confirm(4, slot), step("advance", end - 1, "ok"),
            step("state", end - 1, "running"),
            ask(end - 1, target, "early", actor=B), step("confirm", end - 1, "no", actor=B, slot="early"),
            step("advance", end, "ok"), ask(end, target, "next", actor=B), confirm(end, "next", actor=B),
            step("state", end, "idle"), step("settle", end, "no", slot=slot),
            settle(end + 1, "next", target, actor=B), step("settle", end + 1, "no", actor=B, slot="next"),
        ], window=window, ttl=ttl)

    add("preview-window", [
        ask(1, "a"), step("advance", 5, "ok"), step("state", 5, "preview"),
        step("advance", 6, "ok"), step("state", 6, "idle"), step("confirm", 6, "no"),
    ], window=5)
    add("history-after-short-ttl", [
        ask(1, "a"), ask(2, "b", "edit"), step("advance", 7, "ok"), step("state", 7, "idle"),
        step("previous", 8, "preview/mark/a", slot="back"), step("confirm", 8, "no"),
        *finish(9, "back", "a"),
    ], ttl=5)

    pair = [ask(1, "a"), confirm(2), ask(3, "b", "other", actor=B)]
    for phase in ("confirm", "settle", "effect"):
        cancel = dict(hook="stop-effect" if phase == "effect" else "stop-guard", events=("stop/owner",))
        add("stop-other-" + phase, [
            *pair, confirm(4, "other", actor=B, **(cancel if phase == "confirm" else {})),
            settle(5, "other", "b", actor=B, **(cancel if phase != "confirm" else {})),
            step("settle", 5, "no", actor=B, slot="other"),
            step("state", 5, "idle"), ask(6, "a", "take", actor=B), confirm(6, "take", actor=B),
            step("settle", 6, "no"), settle(7, "take", "a", actor=B),
            ask(8, "a", "fresh"), *finish(9, "fresh", "a"),
        ])
    add("stop-self-before-effect", [
        ask(1, "a"), confirm(2), step("settle", 3, "no", "stop/owner", value="stop-self"),
        step("state", 3, "idle"), step("settle", 3, "no"),
        ask(4, "a", "fresh"), *finish(5, "fresh", "a"),
    ])
    add("nested-public-cancel", [
        *pair, confirm(4, "other", actor=B, hook="cancel-guard", events=("cancel/no",)),
        settle(5, "other", "b", actor=B, hook="cancel-effect", events=("cancel/no",)),
        step("state", 5, "running"), settle(6, "original", "a"), step("settle", 6, "no"),
    ])

    add("no-offer", [
        step("advance", 50, "ok"), step("ask", 51, "hold", value="The rusktray, please."),
        step("state", 51, "idle"), step("confirm", 51, "no"),
    ])
    for op in ("begin", "offer"):
        reply = (step("submit", 51, "stale", value=MARK["b"]) if op == "begin" else
                 step("ask", 51, "hold", value="The rusktray, please."))
        add("backdated-" + op, [
            step("advance", 50, "ok"), step(op, 6 if op == "begin" else 3, "no"),
            reply, step("state", 51, "idle"), step("confirm", 51, "no"),
            ask(52, "b", "fresh"), *finish(53, "fresh", "b"),
        ])
    return plans, answers
