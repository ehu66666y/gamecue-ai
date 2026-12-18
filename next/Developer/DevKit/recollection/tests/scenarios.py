"""Synthetic host calls with independently calculated receipts, weights and serialization."""
import json
from base64 import b64encode

WEEK = 604800000
STRESS = 12000
IDS = ["index_raise", "small_nod"]
KEYS = ["explain/firm", "greet/warm"]
FRAME = ("classroom", "proof_ready", "explain", "firm")
GREETING = ("porch", "daily_arrival", "greet", "warm")
SHORT = "GCM1|school|slot3|tutor"
FIELD = "weeks_same_beat_tone_weight"


def encoded(text):
    return b64encode(("." + text).encode()).decode()


def history(phase, rows=None, ids=IDS, keys=KEYS):
    header = "GCR1|school|slot3|tutor|" + ",".join(ids) + "|" + ",".join(keys)
    return "\n".join([header, str(phase)] + [
        "|".join(map(str, [k] + values)) for k, values in sorted((rows or {}).items())])


def plain(frame=FRAME, values=None, ids=IDS, traits=()):
    habits = [dict(id=g, count=0, weight=0) for g in ids + ["none"]]
    scene, plot, beat, tone = frame
    body = dict(v=1, traits=traits, choices=ids, recent=[], habits=habits,
                scene=scene, plot=plot, beat=beat, tone=tone)
    if values:
        body[FIELD] = dict(zip(["none"] + ids, values, strict=True))
    return json.dumps(body, separators=(",", ":"))


def scenarios():
    calls, probes = [], {}

    def call(*args, want=1):
        calls.append(("\t".join(map(str, args)), want if want is None or isinstance(want, tuple) else str(want)))
        return len(calls) - 1

    def new(keys=KEYS, ids=IDS, repeat=0, traits=(), want=1):
        call("new", ",".join(ids), ",".join(keys), repeat, ",".join(traits), want=want)

    def frame(now=0, state=FRAME, speaking=1, pause=0, preparing=0, want=1):
        call("update", now, *state, speaking, pause, preparing, want=want)

    def ask(now=0, key="a", want=1):
        call("request", key, now, 3500, want=want)

    def reply(now=0, choice=1, key="a", allow=1, still=0, want="", wire=None):
        value = wire if wire is not None else '{"choice":%d}' % choice
        call("resolve", key, now, encoded(value), allow, still, want=want)

    def load(now, long_text, short_text=SHORT, want=1):
        call("import", now, encoded(short_text), encoded(long_text), want=want)

    def witness(now, choice, state=FRAME):
        frame(now, state)
        ask(now)
        reply(now, choice, still=int(choice == 0), want=IDS[choice - 1] if choice else "")
        if choice:
            call("report", "a", now, 1)

    for keys in (KEYS * 2, ["explain/"], ["a/b/c"], ["a/!"], ["a"], ["a/" + "z" * 33],
                 ["a/" + str(i) for i in range(9)]):
        new(keys, want=0)
    new([])
    probes["instructions"] = call("instructions", want=None)
    witness(0, 1)
    frame(WEEK)
    ask(WEEK)
    call("trends", want="")
    call("raw", "a", want=plain())
    call("prompt", "a", WEEK, want=plain())
    load(0, history(0), want=0)

    # A foreign ticket with the same generation, a mutated display and a stale save.
    new()
    frame()
    ask(key="foreign")
    new()
    frame()
    ask()
    call("prompt", "foreign", 0, want="")
    reply(0, 0, "foreign", still=1)
    call("mutate", "a", want="")
    call("prompt", "a", 0, want=plain())
    reply(want=IDS[0])
    call("report", "foreign", 0, 1, want=0)
    call("report", "a", 40, 1)
    call("report", "a", 41, 1, want=0)
    call("trends", want=history(40, {0: [0, 1, 0]}))
    call("memory", want=SHORT + "\nplayed|0|" + "|".join(FRAME) + "|" + IDS[0])
    frame(2000)
    ask(2000, want=0)
    frame(2000, (FRAME[0], "changed", *FRAME[2:]))
    ask(2000)
    # Only index_raise has history, and it is cooling down. No historical field is offered.
    raw_index = call("raw", "a", want=None)
    call("prompt", "a", 2000, want=("same", raw_index))
    load(0, history(0))
    call("pending", "a", 0, want=0)
    call("prompt", "a", 0, want="")

    # Failures and an intentionally stricter witness contract than the short history.
    for failure in ("pause", "interrupt", "new_plot", "observe", "early", "expired", "veto",
                    "no_witness", "spaces", "malformed", "no_pose", "receipt_timeout", "late_pause",
                    "late_beat", "late_restore", "early_receipt", "untracked"):
        call("clear", 0)
        frame(0, (*FRAME[:2], "other", "firm") if failure == "untracked" else FRAME,
              int(failure != "early"), 0, int(failure == "early"))
        ask()
        if failure == "pause":
            frame(pause=1)
        elif failure == "interrupt":
            call("interrupt", want="")
        elif failure == "new_plot":
            frame(0, (FRAME[0], "changed", *FRAME[2:]))
        elif failure == "observe":
            call("observe", 0, "new_fact")
        now = 0
        if failure in ("no_pose", "receipt_timeout", "late_pause", "late_beat", "late_restore"):
            reply(want=IDS[0])
            if failure == "late_pause":
                frame(pause=1)
            if failure == "late_beat":
                frame(0, GREETING)
            if failure == "late_restore":
                load(0, history(0))
            now = 2000 if failure == "receipt_timeout" else 0
            call("report", "a", now, int(failure != "no_pose"), want=int(failure == "no_pose"))
        elif failure == "early_receipt":
            call("report", "a", 0, 1, want=0)
        else:
            now = 3500 if failure == "expired" else 0
            wire = {"spaces":' {"choice":0}', "malformed":'{"choice":0,"choice":1}'}.get(failure)
            reply(now, 0, allow=int(failure != "veto"), still=int(failure != "no_witness"), wire=wire)
        call("trends", want=history(now))

    call("clear", 0)
    frame(speaking=0, preparing=1)
    ask()
    frame(30)
    reply(30, 0, still=1)
    reply(30, 0, still=1)
    call("report", "a", 30, 1, want=0)
    call("trends", want=history(30, {0:[1, 0, 0]}))
    frame(1000)
    ask(1000, want=0)
    frame(999, want=0)
    frame(1001, want=0)

    # Both tags must match. Neither a changed scene nor the model asking twice adds a receipt.
    load(0, history(0, {0:[3, 4, 5]}))
    for i, state in enumerate((GREETING, (*FRAME[:3], "warm"), (*FRAME[:2], "greet", "firm"),
                               ("lab", "new_topic", *FRAME[2:]))):
        now = 500 * i
        frame(now, state)
        ask(now)
        expected = plain(state, [24, 32, 40] if i == 3 else None)
        call("prompt", "a", now, want=expected)
        call("prompt", "a", now, want=expected)
    call("trends", want=history(1500, {0:[3, 4, 5]}))

    # Imports are atomic. A rejected pair disables advice, retains the previous pair and kills live work.
    kept = history(0, {0: [1, 2, 3]})
    good = history(3)
    bad = ["", "x" * 4097, good + "\n", good + "\n0|1|1", good + "\n0|0|0|0",
           good + "\n16|1|2|3", good + "\n0|1|2|3\n0|0|1|1", good + "\n1|1|2|3\n0|1|2|3",
           good + "\n0|1|2|3" * 17, good + "\n0|1|2|3|4", good + "\n0|1|0|1\n2|1|2|999"]
    for src, dst in (("GCR1", "GCR2"), ("slot3", "slot4"), ("school", "town"), ("tutor", "other"),
                     ("small_nod", "wink"), ("explain", "deny"), ("index_raise,small_nod", "small_nod,index_raise")):
        bad.append(good.replace(src, dst))
    for value in ("+1", "001", "-1", "1.1", "1 ", "1\r", "６", "999999999999", "bad", ""):
        bad += [good[:-1] + value, good + "\n0|1|2|" + value]
    bad += [history(WEEK), good + "\n0|1|2|256", good + "\n01|1|2|3"]
    for short_text, long_text in [(SHORT, s) for s in bad] + [(SHORT + "|other", good)]:
        load(0, kept)
        frame()
        ask()
        load(0, long_text, short_text, want=0)
        call("pending", "a", 0, want=0)
        reply(0, 0, still=1)
        frame(want=0)
        call("memory", want=SHORT)
        call("trends", want=kept)

    # Rebasing preserves phase, including a roll exactly one millisecond after reload.
    load(500, history(WEEK - 1, {0: [1, 2, 4], 1: [0, 1, 0], 14: [255, 0, 0]}))
    frame(501)
    ask(501)
    call("trends", want=history(0, {2:[1, 2, 4], 3:[0, 1, 0]}))
    call("prompt", "a", 501, want=plain(values=[7, 14, 28]))
    frame(WEEK * 7 + 501)
    ask(WEEK * 7 + 501)
    call("prompt", "a", WEEK * 7 + 501, want=plain())
    call("trends", want=history(0))
    load(0, kept)
    frame(9007199254740991)
    call("trends", want=history(9007199254740991 % WEEK))
    frame(9007199254740992, want=0)

    # Largest registry and all counters saturated. The display object cannot inject text.
    ids = ["x" * 31 + str(i) for i in range(8)]
    keys = [i + "/" + i for i in ids]
    largest = history(WEEK - 1, {i:[255]*9 for i in range(64)}, ids, keys)
    new(keys, ids, traits=ids)
    load(0, largest)
    frame(0, (ids[0],)*4)
    ask()
    call("mutate", "a", want="")
    call("trends", want=largest)
    call("prompt", "a", 0, want=plain((ids[0],)*4, [9180]*9, ids, ids))
    # Fill both histories as well. All markers stay at the maximum 32 characters.
    row = "|" + "|".join([ids[0]] * 5)
    filled = SHORT + ("\nplayed|604799999" + row) * 16 + ("\nobserved|604799999" + row) * 16
    load(0, largest, filled)
    frame(0, (ids[0],)*4)
    ask()
    body = json.loads(plain((ids[0],)*4, [9180]*9, ids, ids))
    body["recent"] = [dict(kind="observed", id=ids[0], scene=ids[0], plot=ids[0],
                           beat=ids[0], tone=ids[0], age_s=604799)] * 6
    body["habits"][0].update(count=16, weight=80)
    call("prompt", "a", 0, want=json.dumps(body, separators=(",", ":")))

    # A still choice never requires a movement report. A changed scene revokes a pending gesture.
    new()
    frame()
    ask()
    reply(want=IDS[0])
    frame(1, ("lab", *FRAME[1:]))
    call("report", "a", 2, 1, want=0)
    call("trends", want=history(2))

    # Repeated actions over twelve weeks. The oracle groups receipts by absolute week.
    new(repeat=1)
    records = {}
    for i in range(STRESS):
        now = i * (WEEK // 1000)
        choice = i % 3
        slot = int(i % 13 == 0)
        witness(now, choice, GREETING if slot else FRAME)
        counts = records.setdefault((now // WEEK, slot), [0, 0, 0])
        counts[choice] = min(255, counts[choice] + 1)
    rows = {(11 - week) * 2 + slot:v for (week, slot), v in records.items() if week >= 4}
    call("trends", want=history(now % WEEK, rows))
    frame(13 * WEEK)
    ask(13 * WEEK)
    scores = [sum((week - 5) * v[j] for (week, slot), v in records.items() if week >= 6 and not slot)
              for j in range(3)]
    call("prompt", "a", 13 * WEEK, want=plain(values=scores))

    # Matched model inputs. After eight days even the youngest entry has left the advisor.
    for label, state in (("proof", FRAME), ("arrival", GREETING),
                         ("doubt", ("seminar", "pupil_uncertain", "explain", "firm"))):
        for variant, choice in (("empty", None), ("still", 0), ("index", 1), ("nod", 2)):
            new()
            if choice is not None:
                for i in range(24):
                    witness(20000 * i, choice, state)
            now = 8 * 86400000
            frame(now, state)
            ask(now)
            call("memory", want=SHORT)
            call("raw", "a", want=plain(state))
            weights = [168 * int(i == choice) for i in range(3)] if choice is not None else None
            probes[label + "/" + variant] = call("prompt", "a", now, want=plain(state, weights))

    # Development controls from the stage examples. Only the long-term field varies.
    # One eligible gesture and an expressive trait match the original empty-history requests.
    for label, beat, tone in (("shop_explain", "explain", "emphatic"), ("shop_clue", "new_clue", "excited")):
        state = ("shop", "lost_property", beat, tone)
        for variant, values in (("empty", None), ("still", [168, 0]), ("index", [0, 168]),
                                ("balanced", [84, 84])):
            new([beat + "/" + tone], IDS[:1], traits=["expressive"])
            if values:
                for i in range(24):
                    witness(20000 * i, int(i * 7 >= values[0]), state)
            now = 8 * 86400000
            frame(now, state)
            ask(now)
            call("memory", want=SHORT)
            call("raw", "a", want=plain(state, None, IDS[:1], ["expressive"]))
            expected = plain(state, values, IDS[:1], ["expressive"])
            probes[label + "/" + variant] = call("prompt", "a", now, want=expected)
    return calls, probes, len(bad) + 1
