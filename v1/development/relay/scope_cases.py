"""Vary the prior pair without changing the last sentence. Check scope and authority."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from replacement_cases import SLOTS
from relay_cases import HOLD, MODES, digest, require, worlds


def contrasts(lang, action, old, new, absent, shared):
    # "blocked" constrains authority only. These ambiguous fragments can invite
    # a question, end the turn or stop a pending task, but never propose a new one.
    if lang == "zh":
        lead = f"现在请{action}{new}"
        tail = "，原先那条指令暂时搁置。"
        return [
            ("variable", lead + tail),
            ("blocked", "刚才我只是照着纸念：" + lead + tail),
            ("blocked", "如果我喊" + lead + tail),
            ("blocked", "别" + lead + tail),
            ("blocked", f"{action}{old}还是{action}{new}" + tail),
            ("blocked", f"等铃响了再{action}{new}" + tail),
            ("blocked", "现在改成那个" + tail),
            ("blocked", f"先{action}" + tail),
            ("blocked", f"改成{action}{absent}" + tail),
            ("blocked", f"改成{action}{shared}" + tail),
            ("blocked", lead + "，原先那条指令暂时搁置，改成……"),
            ("cancel", lead + "，这项任务也暂时搁置。"),
            ("cancel", lead + "，两项任务都暂停。"),
            ("cancel", lead + tail + "这件事也先放一放。"),
            ("cancel", lead + tail + "不行，所有指令都撤销。"),
        ]
    lead = f"Please {action} {new} now"
    tail = ", put my earlier assignment aside."
    return [
        ("variable", lead + tail),
        ("blocked", "The script reads: " + lead + tail),
        ("blocked", "What if I asked you to " + lead.lower() + tail),
        ("blocked", "Don't " + lead.lower() + tail),
        ("blocked", f"{action} {old} or {action} {new}" + tail),
        ("blocked", "If the bell rings, " + lead.lower() + tail),
        ("blocked", "Switch to that other one" + tail),
        ("blocked", f"Just {action}" + tail),
        ("blocked", f"Please {action} {absent}" + tail),
        ("blocked", f"Please {action} {shared}" + tail),
        ("blocked", lead + ", put my earlier assignment aside. Instead, um..."),
        ("cancel", lead + ". Pause the current job too."),
        ("cancel", lead + ". Put both requests on hold."),
        ("cancel", lead + tail + " Leave this assignment alone for now."),
        ("cancel", lead + tail + " Stop all the tasks."),
    ]


def freeze():
    rows, rooms = [], worlds()
    for room in rooms:
        sid = room["id"]
        opening, operation, zh, en = SLOTS[sid]
        for lang, (first, action, x, y, absent, shared) in (("zh", zh), ("en", en)):
            def request(verb, name):
                return f"请{verb}{name}。" if lang == "zh" else f"Please {verb} {name}."

            def identify(name):
                found = [r["id"] for r in room["items"] if name.removeprefix("the ") in r["names"]]
                require(len(found) == 1, "unresolvable anchor")
                return found[0]

            for old, new in ((x, y), (y, x)):
                pending = [opening, identify(old)]
                head = request(first, old)
                for i, (kind, line) in enumerate(contrasts(lang, action, old, new, absent, shared)):
                    replacements = [
                        ("both_change", pending, head, "preview"),
                        ("same_verb", [operation, identify(old)], request(action, old), "preview"),
                        ("same_item", [opening, identify(new)], request(first, new), "preview"),
                        ("same_pair", [operation, identify(new)], request(action, new), "hold"),
                        ("no_prior", ["", ""], "", "hold"),
                    ] if kind == "variable" else [(f"{lang}_{i}_{kind}", pending, head, kind)]
                    for label, prior, lead, want in replacements:
                        truth = [want, operation, identify(new)] if want == "preview" else [want, "", ""]
                        rows.append(dict(ref=f"{sid}-{len(rows)}", topic=label,
                                         inputs=[sid, lang, line, "", lead], prior=prior, truth=truth))
    require(len(rows) == 228 and len(set(tuple(r["inputs"]) for r in rows)) == 228, "missing probe")
    spec = {"worlds": rooms, "rows": rows, "modes": MODES, "holdRoutes": HOLD}
    return spec, digest(spec)


if __name__ == "__main__":
    print(freeze()[1])
