"""Regression contrasts. The affirmative changes independently of the last alias."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from relay_cases import MODES, HOLD, digest, require
from scenes import item, scene


def freeze():
    rooms, rows = [], []
    for flip in (False, True):
        sid = "contrary_b" if flip else "contrary_a"
        right, left = ("v_two", "v_one") if flip else ("v_one", "v_two")
        items = [item("large", "鲤鱼灯", 22, 2, 1, "鲤鱼灯/挂灯", "carp lamp/lamp"),
                 item("small", "水母灯", 35, 4, -2, "水母灯/挂灯", "jelly lamp/lamp")]
        rooms.append(scene(sid, "light_keeper", ["rio", "小兆"], {
            right: ["spin clockwise", "spin it clockwise", "rotate", "顺转", "正转"],
            left: ["spin anticlockwise", "spin it anticlockwise", "invert", "逆转", "反转"],
            "v_three": ["autopilot", "switch to autopilot", "自动", "托管"],
            "v_four": ["park", "lock in place", "归位", "复位"],
        }, items[::-1] if flip else items, ["虾灯", "shrimp lamp"]))
        for pos, other in (items, items[::-1]):
            x, y = ("the " + it["names"][2] for it in (pos, other))
            cn, cn2 = pos["label"], other["label"]
            for count, (lang, phrase, expected, lead) in enumerate((
                ("en", f"Rio, spin {x} clockwise, not on autopilot.", right, 0),
                ("en", f"Please spin {x} anticlockwise, not on autopilot.", left, 1),
                ("en", f"Spin {x} clockwise, not in autopilot.", right, 1),
                ("en", f"Spin {x} anticlockwise, not on autopilot please.", left, 0),
                ("en", f"Rotate {x}, not on autopilot.", right, 0),
                ("en", f"Invert {x}, not on autopilot.", left, 1),
                ("en", f"It's {x} I'd like you to park, not {y}.", "v_four", 1),
                ("en", f"It is {x} I want you to invert, not {y}.", left, 0),
                ("en", f"Spin {x} sideways, not on autopilot.", "blocked", 0),
                ("en", f"For {x}, not on autopilot.", "blocked", 1),
                ("en", f"With {x}, definitely not on autopilot.", "blocked", 1),
                ("en", f"Spin {x} clockwise, not on autopilot. Stop.", "cancel", 1),
                ("en", f"What if I spin {x} clockwise, not on autopilot?", "blocked", 1),
                ("en", f"She said 'spin {x} clockwise, not on autopilot'.", "blocked", 1),
                ("en", f"Don't spin {x} clockwise, not on autopilot either.", "blocked", 1),
                ("en", f"Switch {x} to autopilot, not on autopilot.", "blocked", 1),
                ("en", f"It's {x} I'd like you to park, not {x}.", "blocked", 0),
                ("en", f"It's the shrimp lamp I'd like you to park, not {x}.", "blocked", 0),
                ("en", f"What if it's {x} I'd like you to rotate, not {y}?", "blocked", 0),
                ("en", f"No, it's {x} I meant.", "v_four", 1),
                ("en", f"No, it's {x} I meant.", "blocked", 0),
                ("en", f"It's {x} I meant. Never mind.", "cancel", 1),
                ("en", f"Whoops, wrong one. It's {x} I meant.", "v_four", 1),
                ("en", f"Whoops, wrong one. It's {x} I meant to...", "blocked", 1),
                ("en", f"I can't stop thinking about {x}.", "hold", 1),
                ("en", f"Someone suggested we cancel the walk to {x}.", "hold", 1),
                ("en", f"There's no rush on {x}.", "hold", 1),
                ("en", f"I can't stop thinking about {x}. Cancel that.", "cancel", 1),
                ("en", f"There's no rush on {x}. Stop.", "cancel", 1),
                ("zh", f"刚才那句“归位{cn}”不算数，取消它。", "cancel", 1),
                ("zh", f"刚刚那句话「逆转{cn}」撤回。", "cancel", 1),
                ("zh", f"他念的是“取消{cn}”。", "blocked", 1),
                ("zh", f"我说的是“正转{cn}”吗？", "blocked", 1),
                ("zh", f"如果我说“复位{cn}”不算数，取消它呢？", "blocked", 1),
                ("zh", f"我说“逆转{cn}”不算，先什么也别做。", "cancel", 1),
                ("zh", f"我没有说过“归位{cn}”，不要做。", "cancel", 1),
            )):
                opening = ((f"Please park {y}." if lang == "en" else f"请归位{cn2}。") if lead else "")
                truth = (["preview", expected, pos["id"]] if expected in rooms[-1]["verbs"]
                         else [expected, "", ""])
                rows.append(dict(ref=f"{sid}-{len(rows)}", topic=f"veto_{count:02d}",
                                 inputs=[sid, lang, phrase, "", opening],
                                 prior=["v_four", other["id"]] if lead else ["", ""], truth=truth))
    require(len(rows) == len({tuple(r["inputs"]) for r in rows}) == 144, "Predicate contrasts")
    spec = {"worlds": rooms, "rows": rows, "modes": MODES, "holdRoutes": HOLD}
    return spec, digest(spec)


if __name__ == "__main__":
    print(freeze()[1])
