"""Positive and adversarial continuations in a print studio.

Each positive has siblings with a missing antecedent, a different unit,
a mismatched old verb, a withdrawn tail or an incompatible noun.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from relay_cases import MODES, HOLD, digest, require
from scenes import item, scene


def freeze():
    rooms, rows = [], []
    for swap in (False, True):
        sid = "posters_b" if swap else "posters_a"
        print_id, seal_id = ("seal", "print") if swap else ("print", "seal")
        # Opaque IDs and item order must have no say in the result.
        items = [item("cobalt", "竹林画", 31, 1, 1, "竹林画/竹林/版画", "bamboo print/bamboo/picture"),
                 item("rose", "云海画", 68, 2, -1, "云海画/云海/版画", "cloud print/clouds/picture")]
        room = scene(sid, "printer", ["miles", "小管"], {
            print_id: ["print", "make a print", "印刷", "印一张", "复印", "印出来"],
            seal_id: ["stamp", "seal", "盖章", "加印章", "盖个印", "盖上印章"],
            "stamp": ["profile", "put on profile", "画像", "画像处理"],
            "reset": ["reset", "reframe", "装裱", "装起来", "重置"],
        }, items[::-1] if swap else items, ["池塘画", "pond print"])
        rooms.append(room)
        for current, other in (items, items[::-1]):
            x, y = current["label"], other["label"]
            old, new = current["id"], other["id"]
            xx = "the " + current["names"][3]
            yy = "the " + other["names"][3]
            for i, (lang, txt, opening, expected, target) in enumerate((
                ("zh", "我改主意了，这画盖个章吧。", "p", seal_id, old),
                ("zh", "改一下，给它盖个章。", "p", seal_id, old),
                ("zh", f"给{y}盖个章。", "", seal_id, new),
                ("zh", f"再来一张{y}的。", "p", print_id, new),
                ("zh", "等下，先给它盖章，印刷的事回头再说。", "p", seal_id, old),
                ("zh", "先把这个装裱，印刷之后再做。", "p", "reset", old),
                ("zh", f"别扔{x}，装裱就好。", "", "reset", old),
                ("zh", f"把{x}装起……先别装，盖章就好。", "", seal_id, old),
                ("zh", f"{x}别让它沾灰，麻烦你装裱一下。", "", "reset", old),
                ("zh", "改一下，这车盖个章吧。", "p", "blocked", ""),
                ("zh", "改一下，这画盖个章吧。", "", "blocked", ""),
                ("zh", "等下，给它盖章，装裱的事回头再说。", "p", "blocked", ""),
                ("zh", "等下，给它印刷，印刷的事以后再说。", "p", "blocked", ""),
                ("zh", f"再来一份{y}的。", "p", "blocked", ""),
                ("zh", f"再来一张{y}的。", "s", "blocked", ""),
                ("zh", f"再来一张{y}的。", "", "blocked", ""),
                ("zh", f"把{y}装起……先别装，装裱就行。", "p", "blocked", ""),
                ("zh", f"别碰{x}，盖章就行。", "p", "blocked", ""),
                ("zh", f"别扔{x}，盖章就好。还是撤回。", "p", "cancel", ""),
                ("zh", "改了一下主意，把它盖个章吧。先别做。", "p", "cancel", ""),
                ("en", "Scratch the print idea. Stamp that one, please.", "p", seal_id, old),
                ("en", "Drop the stamp request. Print it instead.", "s", print_id, old),
                ("en", "Wait, it's still wet. Just reframe it instead.", "p", "reset", old),
                ("en", f"Leave {xx} on profile for me.", "", "stamp", old),
                ("en", f"I'll be in my office. Put {yy} on profile this time.", "s", "stamp", new),
                ("en", "Scratch the print idea. Stamp that one, please.", "", "blocked", ""),
                ("en", "Scratch the print idea. Stamp that one, please.", "s", "blocked", ""),
                ("en", "Scratch the print idea. Print it instead.", "p", "blocked", ""),
                ("en", "Scratch the print idea. Stamp that one. Wait, stop.", "p", "cancel", ""),
                ("en", "Wait, it's still wet. Just reframe it instead.", "", "blocked", ""),
                ("en", "If it's still wet, just reframe it instead.", "p", "blocked", ""),
                ("en", f"She says 'leave {yy} on profile for me'.", "p", "blocked", ""),
                ("en", "I'll be at work. Leave the picture on profile.", "s", "blocked", ""),
                ("en", "Leave the pond print on profile for me.", "s", "blocked", ""),
                ("en", f"Do not leave {xx} on profile for me.", "", "blocked", ""),
                ("en", f"Put {yy} on profile. Scratch that.", "p", "cancel", ""),
            )):
                first = ""
                prior = ["", ""]
                if opening:
                    first = (("请印刷" if opening == "p" else "请盖章") + x + "。" if lang == "zh"
                             else ("Please print " if opening == "p" else "Please stamp ") + xx + ".")
                    prior = [print_id if opening == "p" else seal_id, old]
                if not opening and current is items[1] and i in (10, 25, 29):
                    txt = ("小管，" if lang == "zh" else "Miles, ") + txt
                truth = ["preview", expected, target] if target else [expected, "", ""]
                rows.append(dict(ref=f"{sid}-{len(rows)}", topic=f"continue_{i:02d}",
                                 inputs=[sid, lang, txt, "", first], prior=prior, truth=truth))
    require(len(rows) == len({tuple(row["inputs"]) for row in rows}) == 144, "Missing continuation")
    spec = {"worlds": rooms, "rows": rows, "modes": MODES, "holdRoutes": HOLD}
    return spec, digest(spec)


if __name__ == "__main__":
    print(freeze()[1])
