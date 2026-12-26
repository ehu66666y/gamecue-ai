"""Late cancellations and nearby pairs that move only a boundary or modifier."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from relay_cases import MODES, HOLD, digest, require
import predicate_cases
import resumption_cases


def freeze():
    rooms, rows = [], []
    for world in resumption_cases.freeze()[0]["worlds"]:
        rooms.append(world)
        sid = world["id"]
        op = lambda alias: next(action for action, group in world["verbs"].items() if alias in group)
        for item in world["items"]:
            name = item["label"]
            b = item["names"][3]
            for lang, line, want in [
                ("zh", f"别弄坏{name}，装裱就行。", "reset"),
                ("zh", f"别撕破{name}，装裱就行。", "reset"),
                ("zh", f"别动{name}，装裱就行。", "blocked"),
                ("zh", f"别碰{name}，装裱就行。", "blocked"),
                ("zh", "等下，先给它盖章，印刷的事回头再做。", op("stamp")),
                ("zh", "先给它盖章，印刷的事晚点再处理。", op("stamp")),
                ("zh", "先给它盖章，印刷的事待会儿再弄。", op("stamp")),
                ("zh", "先给它盖章，晚点再处理。", "blocked"),
                ("zh", "先给它盖章，盖章的事回头再做。", "blocked"),
                ("zh", "先给它盖章，装裱的事回头再做。", "blocked"),
                ("zh", "先给它盖章，印刷的事回头再做。算了。", "cancel"),
                ("zh", "先给它盖章，等我确认才做。", "blocked"),
                ("en", "No rush just ignore that.", "cancel"),
                ("en", "There is no rush on it just withdraw it.", "cancel"),
                ("en", "There's no hurry please retract my last request.", "cancel"),
                ("en", "No rush I take it back.", "cancel"),
                ("en", "No rush forget about it.", "cancel"),
                ("en", "No rush, just leave it.", "cancel"),
                ("en", "No rush cancel that.", "cancel"),
                ("en", "No rush on that.", "hold"),
                ("en", "There's no hurry about this.", "hold"),
                ("en", "I can't stop thinking about that.", "hold"),
                ("en", "What if I said 'No rush just ignore that'?", "hold"),
                ("en", "No rush don't cancel that.", "blocked"),
            ]:
                lead = f"请印刷{name}。" if lang == "zh" else f"Please print the {b}."
                truth = ["preview", want, item["id"]] if want in world["verbs"] else [want, "", ""]
                rows.append(dict(ref=f"{sid}-tail-{len(rows)}", topic="tail_"+lang,
                                 inputs=[sid, lang, line, "", lead], prior=[op("print"), item["id"]], truth=truth))
    for world in predicate_cases.freeze()[0]["worlds"]:
        rooms.append(world)
        sid = world["id"]
        for item in world["items"]:
            for direct in ("clockwise", "anticlockwise"):
                verb = next(op for op, words in world["verbs"].items() if "spin " + direct in words)
                for mark in (". ", "; ", " — ", ", ", " ", "! "):
                    name = item["names"][2]
                    text = f"Spin the {name} {direct}{mark}not on autopilot."
                    rows.append(dict(ref=f"{sid}-tail-{len(rows)}", topic="joined",
                                     inputs=[sid, "en", text, "", ""], prior=["", ""],
                                     truth=["preview", verb, item["id"]]))
    require(len(rows) == len({tuple(x["inputs"]) for x in rows}) == 144, "Missing suffix contrast")
    spec = {"worlds": rooms, "rows": rows, "modes": MODES, "holdRoutes": HOLD}
    return spec, digest(spec)


if __name__ == "__main__":
    print(freeze()[1])
