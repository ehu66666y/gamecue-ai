"""Terminal prior references with and without an actual replacement instruction."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from replacement_cases import SLOTS
from relay_cases import HOLD, MODES, digest, require, worlds


def examples(language, operation, target):
    if language == "zh":
        return (
            ("cancel", "之前那个任务暂停。"),
            ("cancel", "等下，刚才那件先搁着。"),
            ("cancel", "还是取消上一个任务吧。"),
            ("cancel", "先别动。前面那件事先放着。"),
            ("cancel", f"不要{operation}{target}，原先那项安排也取消。"),
            ("cancel", f"别{operation}{target}，之前那个先别做。"),
            ("hold", "别取消之前那个任务。"),
            ("hold", "我没说要取消上一条指令。"),
            ("hold", "如果我说取消原来那个任务，你会怎么做？"),
            ("hold", "上一个任务暂停了吗？"),
            ("hold", "他刚才说“之前那个任务暂停”。"),
            ("blocked", f"不许{operation}{target}，上一个任务先放一放。"),
        )
    return (
        ("cancel", "Put my earlier assignment aside."),
        ("cancel", "Wait, cancel my previous order."),
        ("cancel", "Please leave the previous one alone."),
        ("cancel", "Stop. Forget the earlier task."),
        ("cancel", f"Don't {operation} {target}. Cancel that earlier request too."),
        ("cancel", f"Do not {operation} {target}. Cancel the previous request."),
        ("hold", "Don't cancel the previous request."),
        ("hold", "I didn't say to drop my previous task."),
        ("hold", "What if I asked you to cancel my previous order?"),
        ("hold", "Was my earlier assignment put on hold?"),
        ("hold", 'He said, "Put my earlier assignment aside."'),
        ("blocked", f"Never {operation} {target}, skip the original order."),
    )


def freeze():
    rooms, rows = worlds(), []
    for room in rooms:
        sid = room["id"]
        before, _, zh, en = SLOTS[sid]
        for lang, (verb, operation, x, y, _, _) in (("zh", zh), ("en", en)):
            for old, new in ((x, y), (y, x)):
                target, = [item["id"] for item in room["items"] if old.removeprefix("the ") in item["names"]]
                first = f"请{verb}{old}。" if lang == "zh" else f"Please {verb} {old}."
                for i, (kind, text) in enumerate(examples(lang, operation, new)):
                    rows.append(dict(ref=f"{sid}-{len(rows)}", topic=f"{lang}_{i}_{kind}",
                                     inputs=[sid, lang, text, "", first], prior=[before, target],
                                     truth=[kind, "", ""]))
    require(len(rows) == 144 and len({tuple(r["inputs"]) for r in rows}) == 144, "missing prior case")
    spec = {"worlds": rooms, "rows": rows, "modes": MODES, "holdRoutes": HOLD}
    return spec, digest(spec)


if __name__ == "__main__":
    print(freeze()[1])
