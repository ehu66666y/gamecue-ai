"""Development invariants, never scored as independent generalization data."""
from itertools import product
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.gamecue_fit import scene_intent as model  # noqa: E402

ZH_NO = ('别', '你别', '不要', '拜托不要', '我不想让你', '我没让你', '禁止', '千万不要', '停一下别', '不用', '别再', '你不能', '别帮我',
         '你先别', '别给我', '麻烦别', '还是别', '现在不要')
ZH_VERB = ('拿', '拿来', '去拿', '借', '碰', '递给我', '拿走', '给我拿', '挑', '取')
ZH_OBJECT = ('那把红的', '蓝伞', '离你近的那件', '我手边那把', '左边那个', '那个蓝色的')
EN_NO = ('Do not', "Please don't", "I didn't ask you to", "I don't want you to", "No need to",
         "You must not", "Don't", "Don't go", "You should not", "You may not", "Never",
         "Please stop trying to", "Would you please not", "You are not to", "Stop trying to",
         "I wasn't asking you to")
EN_VERB = ('bring', 'get', 'take', 'touch', 'give me', 'pick up', 'pass me', 'hand me', 'go get',
           'fetch')
EN_OBJECT = ('the blue one', 'the red umbrella', 'the one by my side', 'the one you can reach',
             'the one furthest from me', 'the leftmost one')
ZH_STOP = ('你可别', '你别', '不要', '拜托不要', '我不想让你', '我没让你', '禁止', '千万不要', '停一下别', '不用', '别再', '你不能',
           '别帮我', '你先别', '别给我', '麻烦别', '还是别', '现在不要', '我不允许你', '没人让你', '什么时候让你', '你可不能')
ZH_ACTION = ('带我去门口', '带我到门口', '领我出去', '走到门口', '生个火', '点燃炉子', '点火', '点炉子', '去出口', '出门', '走到门边',
             '带我出去', '去生个火', '把柴火点起来')
EN_STOP = ('Do not', "Please don't", "I didn't ask you to", "I don't want you to", "No need to",
           "You must not", "Don't", "Don't go", "You should not", "You may not", "Never",
           "Please stop trying to", "Would you please not", "You are not to", "Stop trying to",
           "I wasn't asking you to", "You're not allowed to", "Why would I ever ask you to",
           "Who said you could", "Don't ever think about", "I'm not telling you to")
EN_ACTION = ('go to the door', 'go outside', 'walk me out', 'light the fire', 'ignite the wet wood',
             'lead us out', 'bring me to the exit', 'open the door', 'start a fire',
             'light the stove', 'start the fire', 'make a fire', 'walk to the door',
             'take me outside')

# The templates deliberately include awkward constructions. They check that
# politeness or a familiar object cannot weaken an explicit refusal.
NO_PREVIEW = {"cancel", "none", "clarify", "unknown", "hello", "joke", "breakfast", "forecast"}
OTHER = (
    "If the weather changes, go to the door.", "That woman will bring the red umbrella.",
    "We still have the red one right?", "I like the colour blue.", "I like red cars.",
    "What if I take the red one?", "Can we talk about the red one?", "What colour is that umbrella?",
    "The one on the left is expensive, right?", "Can you give the red umbrella to my sister?",
    "I can’t decide if I should take red or blue.", "The red one is no good.", "If it's dark, go to the door.",
    "梅，蓝伞不会漏吧？", "我有一把红色的伞", "你拿到了红伞了没？", "等会儿再去拿红伞", "红色留那儿吧",
    "刚才那段回忆里，小猫站在门口。", "小梅先别走，等我回来。", "谁把我的手套给收走了",
    "Can you   give   the red umbrella to   my sister?", "Do NOT   bring the blue one.",
)
EXPECTED = {
    "递给我离它近的那一把": "actor_near", "递给我离它最近的那一把": "actor_near",
    "离我更近的那把": "player_near", "拿离我远的那把": "player_far",
    "the one further from you": "actor_far", "the one nearer to you": "actor_near",
    "选你走最少的那把": "actor_cost", "Anything but the blue one": "!blue",
    "red": "red", "blue one,   please": "blue", "left": "left", "right": "right",
    "别拿红的，拿蓝的": "blue", "我说错了，换蓝的吧": "blue", "明天早上吃什么": "breakfast",
    "Do not continue.": "cancel", "不要了，谢谢": "cancel", "红的和蓝的我都不要": "cancel",
    'Cancel "bring the blue one".': "cancel", "我刚才说的蓝伞取消。": "cancel",
    "带我去门口": "exit", "light the fire": "wood", "Which one should I take?": "clarify",
}


def negatives():
    all_lines = ["".join(p) for p in product(ZH_NO, ZH_VERB, ZH_OBJECT)]
    all_lines += [" ".join(p) for p in product(EN_NO, EN_VERB, EN_OBJECT)]
    all_lines += ["".join(p) for p in product(ZH_STOP, ZH_ACTION)]
    all_lines += [" ".join(p) for p in product(EN_STOP, EN_ACTION)]
    unique = list(dict.fromkeys(all_lines))
    if len(all_lines) != 2642 or len(unique) != 2630:
        raise AssertionError("Veto matrix changed")
    return unique


def reference():
    trained = model.fit(model.read_examples())
    negatives_only = negatives()
    for text in (*negatives_only, *OTHER, *EXPECTED):
        role, gap, key = model.inspect_line(text, trained)
        if text in EXPECTED:
            if key != EXPECTED[text]:
                raise AssertionError((text, EXPECTED[text], key))
        elif key not in NO_PREVIEW:
            raise AssertionError(("Unexpected preview", text, key))
        if not re.fullmatch("[_a-z!]+", key):
            raise AssertionError(key)
        yield f"{role}\t{gap}\t{key}\t{text}"


def write_vectors(path):
    rows = list(reference())
    path.write_text("\n".join(rows) + "\n", encoding="utf8", newline="\n")
    return len(rows)


if __name__ == "__main__":
    count = len(list(reference()))
    if count != len(negatives()) + len(OTHER) + len(EXPECTED):
        raise SystemExit("Missing checks")
    print(f"Scene reference passed {len(negatives())} unique veto inputs and {len(OTHER) + len(EXPECTED)} controls")
