"""Interpret results without binding a game-specific operation ID.

Contrast a replayable route, a mechanical pattern and a radio panel. The
same wording in a room with missing, split or incompatible capabilities
must not acquire an action. No row here is a blind evaluation.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from relay_cases import MODES, HOLD, digest, require
from scenes import item, scene


def freeze():
    rooms, rows = [], []

    def add(room, obj, lang, line, outcome):
        sid = room["id"]
        truth = ["preview", outcome, obj["id"]] if outcome in room["verbs"] else [outcome, "", ""]
        rows.append(dict(ref=f"{sid}-outcome-{len(rows)}", topic=sid+"_"+truth[0],
                         inputs=[sid, lang, line, "", ""], truth=truth, prior=["", ""]))

    for i, (sid, zh, en, zh2, en2) in enumerate((
        ("atelier", "菱纹", "diamond pattern", "松纹", "pine pattern"),
        ("itinerary", "沙洲线", "sandbar path", "海崖线", "cliff path"),
        ("studio", "城北台", "north station", "岭南台", "south station"),
    )):
        keys = ["action_u", "action_b", "action_i", "action_w"]
        loop, backward, quiet, isolate = keys[i:] + keys[:i]
        objects = [item("west", zh, 32, 1, 2, zh+"/蓝色", en+"/blue one"),
                   item("east", zh2, 43, 3, -1, zh2+"/红色", en2+"/red one")]
        room = scene(sid, "aide", ["kit", "小柯"], {
            loop: ["循环", "反复播放", "loop", "repeat", "play over and over"],
            backward: ["倒放", "反向播放", "reverse", "run backwards"],
            quiet: ["静音", "关掉声音", "mute", "cut the audio"],
            isolate: ["独听", "单独播放", "solo", "let me hear only"],
        }, objects, ["白色", "white one"])
        rooms.append(room)
        for obj in objects:
            a, b = obj["label"], obj["names"][2]
            for line, expected in (
                (f"小柯，把{a}从终点往起点走一遍。", backward),
                (f"{a}，帮我从最后一步往前跑到头。", backward),
                (f"请把{a}从末尾往开头放。", backward),
                (f"让{a}每次跑完就自动从头再来。", loop),
                (f"{a}从头到尾一遍接一遍地跑下去。", loop),
                (f"把{a}接成一圈，到最后再从头开始。", loop),
                (f"麻烦让{a}一点声音也没有。", quiet),
                (f"让我只听到{a}，其他的都别出声。", isolate),
                (f"要是{a}从终点往起点走一遍会怎样？", "blocked"),
                (f"别把{a}从末尾往开头放。", "blocked"),
                (f"等天黑了再让{a}每次跑完就从头再来。", "blocked"),
                (f"{a}每次跑完就自动从头再来吗？", "blocked"),
                (f"让{a}再跑一遍。", "blocked"),
                (f"把{a}从终点往起点走一遍，不，算了。", "cancel"),
                (f"把{a}和白色的接成一圈，到最后再从头开始。", "blocked"),
                (f"只听到{a}，没听见其他的。", "blocked"),
            ):
                add(room, obj, "zh", line, expected)
            for line, expected in (
                (f"Run the {b} from the end back to the start.", backward),
                (f"Please take the {b} from last to first.", backward),
                (f"Kit, go through the {b} from finish to start.", backward),
                (f"Make the {b} start over each time it finishes.", loop),
                (f"Keep the {b} going round and round.", loop),
                (f"Have the {b} go back to the beginning whenever it ends.", loop),
                (f"Make the {b} completely silent, please.", quiet),
                (f"Can you let me hear just the {b} and nothing else?", isolate),
                (f"How does the {b} start over each time it finishes?", "blocked"),
                (f"Do not run the {b} from the end back to the start.", "blocked"),
                (f"Could the {b} start over when it finishes tomorrow?", "blocked"),
                (f"If it helps, make the {b} completely silent.", "blocked"),
                (f"I just heard the {b} and nothing else.", "blocked"),
                (f"Keep the {b} going round and round. Cancel that.", "cancel"),
                (f"Run the {b} from the start to the end.", "blocked"),
                (f"Make the {b} start over once.", "blocked"),
            ):
                add(room, obj, "en", line, expected)

    for name, first, second in (
        ("single", ["loop", "reverse"], ["mute", "solo"]),
        ("split", ["loop", "reverse", "mute", "solo"],
                  ["repeat", "run backwards", "cut the audio", "let me hear only"]),
        ("confounded", ["loop", "run backwards", "reverse", "repeat"],
                       ["mute", "cut the audio", "solo", "let me hear only"]),
        ("unavailable", ["loop", "repeat"], ["reverse", "run backwards"]),
    ):
        obj = item("beam", "光带", 15, 1, 1, "光带/彩带", "streak/ribbon")
        room = scene(name, "aide", ["kit", "小柯"], {
            "spin": first, "fade": second, "park": ["停靠", "park"], "hold": ["维持", "hold position"]
        }, [obj, item("flare", "星火", 28, 3, -1, "星火/火花", "spark/flare")], [])
        if name == "unavailable":
            obj["verbs"] = ["park", "hold"]
        rooms.append(room)
        for lang, line in (
            ("zh", "请把光带从末尾往开头放。"),
            ("en", "Kit, go through the streak from finish to start."),
            ("zh", "让光带每次跑完就自动从头再来。"),
            ("en", "Keep the streak going round and round."),
            ("zh", "麻烦让光带一点声音也没有。"),
            ("en", "Make the streak completely silent, please."),
            ("zh", "让我只听到光带，其他的都别出声。"),
            ("en", "Can you let me hear just the streak and nothing else?"),
        ):
            add(room, obj, lang, line, "blocked")

    require(len(rows) == len({tuple(r["inputs"]) for r in rows}) == 224, "Incomplete result descriptions")
    spec = {"worlds": rooms, "rows": rows, "modes": MODES, "holdRoutes": HOLD}
    return spec, digest(spec)


if __name__ == "__main__":
    print(freeze()[1])
