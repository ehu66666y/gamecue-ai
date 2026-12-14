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


# Independent clauses that look like commands when their surrounding
# speaker, prohibition or later refusal is dropped. These are development
# checks, not new holdout samples. Fifteen also exercise the original grid.
EN_BLOCK = (
    "I asked you not to ", "Tell her to ", "He'll ", "My mother asked me to ",
    "You aren't allowed to ", "I don't want you to ", "I said you could ", "I didn't mean to ",
    "I never asked you to ", "The sign says ", "The stranger told you to ", "Don't ", "I wouldn't ",
    "I'll never ", "You wouldn't ", "What happens if I ", "Do not ", "I don't need you to ",
    "Why would you ", "You were supposed to ", "We could ", "She wants you to ", "Nobody should ",
    "Yesterday you said to ",
)
EN_EMBEDDED = (
    "take red instead of blue", "pick blue, not red", "go to the door", "bring me the red umbrella",
    "get the one by you", "take the nearest umbrella", "get the one closer to me",
    "choose the one that saves you the walk", "get the fire going", "get the wood burning",
    "choose the blue instead of red", "start a fire", "take the red one for me",
    "choose the right one", "go outside",
)
ZH_BLOCK = (
    "别人说你要", "木牌写着", "我没让你", "我朋友说", "听说你要", "还记得我叫你", "我不会让你", "我只是想问问怎么", "你别", "你不用", "你不要",
    "千万不要", "我不打算", "我不需要你", "上次你说你要", "可以不", "我记得你想", "你妈说要", "我没说要", "说书人刚才让你", "他要", "我并没有叫你",
    "你猜他会不会", "告诉我你会不会",
)
ZH_EMBEDDED = (
    "拿离你近的那把", "给我拿红色的伞", "选红色的，不选蓝色的", "拿我这头的", "拿一把你最顺手的", "去门口", "往外走", "带我出去", "帮我生火", "把火点上",
    "选蓝色", "拿靠我这边的", "选左边的", "点火", "给我拿离我近的", "选省力的那一把", "帮我挑一把你最方便拿的",
)
CROSS_TOPICS = (
    " red", " blue", " flames", " this ", " tomorrow", " those", " the left one", " winter",
    " earlier", " first", " instead", "伞", "算了", "停下", "明天早上", "別拿", "现在",
)
CROSS_STOPS = (
    "Cancel everything.", "Hold on, I changed my mind. Forget it.", "Forget I asked.", "Never mind.",
    "Stop.", "Don't go.", "我不需要了。", "取消。", "请撤回。", "算了，我不想要了。", "不要动，放回去。", "别选了。", "先停下。",
)


def authorities():
    cases = [p + q for p, q in product(EN_BLOCK, EN_EMBEDDED)]
    cases += [p + q for p, q in product(ZH_BLOCK, ZH_EMBEDDED)]
    cases += [p.strip() + ", " + q for p, q in product(CROSS_TOPICS, CROSS_STOPS)]
    if len(cases) != 989 or len(set(cases)) != 989 or len(set(cases) & set(negatives())) != 15:
        raise AssertionError("Authority grid changed")
    return cases


def test_index():
    # Verify the optimization independently of the generated branches.
    # Search every trusted pattern, even those the Python resolver skips.
    from tools.gamecue_fit.scene_prefilter import build, code, literals
    for raw in (r"a?", r"(?:yes|)", r"a{0,3}", r"(?:[a-z]+)?", r"(?=a)", r"(?i:abc)", r"\x20", "🐚"):
        if literals(raw):
            raise AssertionError(("Unsupported or optional literal required", raw))
    for raw, line in [(r"ab?c", "ac"), (r"(?<!m)word|[红蓝]伞", "红伞"),
                      (r"(?:abc|def)?ghi", "ghi"), (r"ab+c", "abbbc"),
                      (r"[abc]{1,3}(?:[我你]|他)", "bc他")]:
        if not re.search(raw, line) or not any(s in line for s in literals(raw)):
            raise AssertionError((raw, line))
    if any(rx.groups for rx in model.CHECKS.values()):
        raise AssertionError("Unexpected capture. Check for an unescaped repeat in a format string.")
    defaults, buckets = build(model.GUARDS, (t for _, t, _ in model.read_examples()))
    index = dict(buckets)
    cases = dict.fromkeys((*negatives(), *authorities(), *OTHER, *EXPECTED))
    for text in cases:
        line = " ".join(text.lower().replace("’", "'").replace("‘", "'").split())
        gate = defaults[:]
        for i in range(len(line)):
            for end in range(i + 1, min(i + 3, len(line)) + 1):
                for idx in index.get(code(line[i:end]), ()):
                    gate[idx] = 1
        for idx, (key, rx) in enumerate(model.CHECKS.items()):
            if not gate[idx] and rx.search(line):
                raise AssertionError(("Prefilter missed a match", key, text))


def reference():
    trained = model.fit(model.read_examples())
    negatives_only = negatives()
    for text in (*negatives_only, *authorities(), *OTHER, *EXPECTED):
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
    test_index()
    count = len(list(reference()))
    if count != len(negatives()) + len(authorities()) + len(OTHER) + len(EXPECTED):
        raise SystemExit("Missing checks")
    print(f"Scene reference passed {len(negatives())} unique veto inputs, {len(authorities())} authority checks and {len(OTHER) + len(EXPECTED)} controls")
