"""A proposed operation must have affirmative evidence outside the veto.

Keep the denial scope fixed as a courtesy tag, a modal, a missing topic
or an inserted classifier changes. Use only the same two open toy worlds.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from relay_cases import MODES, HOLD, digest, require
import predicate_cases
import resumption_cases


def freeze():
    rooms, rows = [], []

    def enter(world, lang, item, line, lead, op, expected):
        sid = world["id"]
        truth = ["preview", expected, item["id"]] if expected in world["verbs"] else [expected, "", ""]
        rows.append(dict(ref=f"{sid}-mode-{len(rows)}", topic=sid+"_"+truth[0],
                         inputs=[sid, lang, line, "", lead], truth=truth,
                         prior=[op, item["id"]] if lead else ["", ""]))

    for room in predicate_cases.freeze()[0]["worlds"]:
        rooms.append(room)
        clockwise, = [k for k, forms in room["verbs"].items() if "spin clockwise" in forms]
        for item in room["items"]:
            x = item["names"][2]
            lead = f"Please park the {x}."
            for text, want in (
                (f"Spin the {x} clockwise. Not on autopilot, okay?", clockwise),
                (f"Spin the {x} clockwise, not on autopilot, please.", clockwise),
                (f"Could you spin the {x} clockwise, not on autopilot?", clockwise),
                (f"Spin the {x} clockwise, definitely not on autopilot today.", clockwise),
                (f"Please spin the {x} clockwise, not on autopilot at all.", clockwise),
                (f"Spin the {x} clockwise, not on autopilot. Cancel that.", "cancel"),
                (f"Spin the {x} clockwise, not on autopilot. Can you do that later?", "blocked"),
                (f"The {x} should not be on autopilot.", "blocked"),
                (f"The {x} shouldn't be on autopilot.", "blocked"),
                (f"The {x} must not be put on autopilot again.", "blocked"),
                (f"Don't put the {x} on autopilot.", "blocked"),
                (f"Please don't leave the {x} on autopilot till tomorrow.", "blocked"),
                (f"Do not set the {x} to autopilot just yet.", "blocked"),
                (f"The {x} isn't supposed to be on autopilot.", "blocked"),
                (f"I'd rather the {x} wasn't on autopilot.", "blocked"),
                (f"Keep the {x} off autopilot, okay?", "blocked"),
                (f"The {x} is never to go on autopilot.", "blocked"),
                (f"Make sure the {x} is not on autopilot, won't you?", "blocked"),
                (f"Why is the {x} not on autopilot?", "blocked"),
                (f"They said the {x} mustn't be on autopilot.", "blocked"),
                ("It should not be on autopilot now.", "blocked"),
                ("It mustn't be on autopilot.", "blocked"),
                ("Please don't put it on autopilot.", "blocked"),
                ("Not on autopilot, okay?", "blocked"),
                ("Keep it off autopilot, please.", "blocked"),
                ("Not on autopilot. Stop.", "cancel"),
            ):
                enter(room, "en", item, text, lead, "v_four", want)

    for room in resumption_cases.freeze()[0]["worlds"]:
        rooms.append(room)
        op = lambda token: next(k for k, terms in room["verbs"].items() if token in terms)
        for item in room["items"]:
            for line, want in (
                ("改一下，给它盖一个章。", op("stamp")),
                ("先给它盖个章。", op("stamp")),
                ("给它盖一下章。", op("stamp")),
                ("麻烦你先给它盖一个章吧。", op("stamp")),
                ("给它盖一个章。还是撤销吧。", "cancel"),
                ("如果有空就给它盖一个章。", "blocked"),
                ("先不要给它盖个章。", "blocked"),
                ("给它盖一下章的事晚点再做。", "blocked"),
                ("你说要给它盖一个章？", "blocked"),
                ("我可没让你给它盖一个章。", "blocked"),
            ):
                enter(room, "zh", item, line, "请印刷" + item["label"] + "。", op("print"), want)
    require(len(rows) == len({tuple(r["inputs"]) for r in rows}) == 144, "Incomplete modal fixture")
    spec = {"worlds": rooms, "rows": rows, "modes": MODES, "holdRoutes": HOLD}
    return spec, digest(spec)


if __name__ == "__main__":
    print(freeze()[1])
