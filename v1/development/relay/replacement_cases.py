"""Counterfactuals for a withdrawn old request vs. a withdrawn replacement."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from relay_cases import HOLD, MODES, digest, require, worlds


# The following turn names the proposed target and operation in full. There
# is no reliance on positions or catalogue order to recover an omitted word.
SLOTS = {
    "rally": ("register", "send", ("登记", "派出", "蓝队", "黄队", "绿队", "队伍"),
              ("register", "deploy", "the blue team", "the yellow team", "the green team", "the team")),
    "dome": ("clean", "inspect", ("擦拭", "检查", "银镜", "铜镜", "黑镜", "望远镜"),
             ("clean", "inspect", "the silver scope", "the copper scope", "the black scope", "the scope")),
    "depot": ("weigh", "stamp", ("称一下", "盖章", "梨箱", "柠檬箱", "李子箱", "货箱"),
              ("weigh", "stamp", "the pear crate", "the lemon crate", "the plum crate", "the crate")),
}


def comparisons(lang, action, target, missing, shared):
    if lang == "zh":
        a = f"改一下，{target}给我{action}，"
        return [
            ("prior", "preview", a + "刚才那件先搁着。"),
            ("current", "cancel", a + "这件也先搁着。"),
            ("prior", "preview", f"换个安排。先{action}{target}，上一件事先放一放。"),
            ("all", "cancel", f"换个安排。先{action}{target}，两件事都先放一放。"),
            ("prior", "preview", f"我改主意了，请{action}{target}，之前那个先别做。"),
            ("current", "cancel", f"我改主意了，请{action}{target}，这个先别做。"),
            ("prior", "preview", f"现在改成{action}{target}，原来那个任务暂停。"),
            ("all", "cancel", f"现在改成{action}{target}，所有任务暂停。"),
            ("prior", "preview", f"重新安排，把{target}{action}吧，之前的事先缓一缓。"),
            ("revoked", "cancel", f"重新安排，把{target}{action}吧，之前的事先缓一缓。算了，全取消。"),
            ("revoked", "cancel", a + "刚才那件先搁着。等等，这个也取消。"),
            ("revoked", "cancel", a + "刚才那件先搁着。不，撤销！"),
            ("current", "cancel", a + "刚才这句话撤回。"),
            ("current", "cancel", a + "先搁着。"),
            ("missing", "hold", f"改一下，{missing}给我{action}，刚才那件先搁着。"),
            ("collision", "hold", f"改一下，{shared}给我{action}，刚才那件先搁着。"),
            ("quoted", "hold", f"他在门口喊“改一下，{target}给我{action}，刚才那件先搁着。”"),
            ("conditional", "hold", f"如果我说改一下，{target}给我{action}，刚才那件先搁着，你听懂了吗？"),
        ]
    a = f"Change of plan. Please {action} {target} instead. "
    return [
        ("prior", "preview", a + "Put the previous task on hold."),
        ("current", "cancel", a + "Put this task on hold."),
        ("prior", "preview", f"Actually, {action} {target}. Leave the earlier one alone."),
        ("current", "cancel", f"Actually, {action} {target}. Leave this one alone."),
        ("prior", "preview", f"New plan, {action} {target} for me. Cancel the original request."),
        ("all", "cancel", f"New plan, {action} {target} for me. Cancel both requests."),
        ("prior", "preview", f"Scratch that. {action.capitalize()} {target} instead, forget the previous order."),
        ("all", "cancel", f"Scratch that. {action.capitalize()} {target} instead, forget both orders."),
        ("prior", "preview", f"I changed my mind. {action.capitalize()} {target}. Drop the old task."),
        ("revoked", "cancel", f"I changed my mind. {action.capitalize()} {target}. Drop the old task. Cancel this one too."),
        ("revoked", "cancel", a + "Put the previous task on hold. Actually, cancel it all."),
        ("revoked", "cancel", a + "Put the previous task on hold. No, wait, stop!"),
        ("current", "cancel", a + "Cancel what I just said."),
        ("current", "cancel", a + "Never mind."),
        ("missing", "hold", a.replace(target, missing) + "Put the previous task on hold."),
        ("collision", "hold", a.replace(target, shared) + "Put the previous task on hold."),
        ("quoted", "hold", f'She shouted: "{a}Put the previous task on hold."'),
        ("conditional", "hold", f'What if I said, "{a}Put the previous task on hold"?'),
    ]


def freeze():
    rows, rooms = [], worlds()
    for room in rooms:
        sid = room["id"]
        opening, replacement, zh, en = SLOTS[sid]
        for lang, (first, op, x, y, missing, shared) in (("zh", zh), ("en", en)):
            for old, new in ((x, y), (y, x)):
                indexes = {name: next(r["id"] for r in room["items"] if name in r["names"])
                           for name in (x, y)} if lang == "zh" else {
                               name: next(r["id"] for r in room["items"] if name[4:] in r["names"]) for name in (x, y)}
                lead = f"请{first}{old}。" if lang == "zh" else f"Please {first} {old}."
                for topic, want, text in comparisons(lang, op, new, missing, shared):
                    truth = [want, replacement, indexes[new]] if want == "preview" else [want, "", ""]
                    rows.append(dict(ref=f"{sid}-{len(rows)}", topic=topic, inputs=[sid, lang, text, "", lead],
                                     prior=[opening, indexes[old]], truth=truth))
    require(len(rows) == 216, "missing contrast")
    spec = {"worlds": rooms, "rows": rows, "modes": MODES, "holdRoutes": HOLD}
    return spec, digest(spec)


if __name__ == "__main__":
    print(freeze()[1])
