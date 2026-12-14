"""Check both generated policies and exercise speech acts independently of object IDs."""
from itertools import product
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/gamecue_fit"))
import command_grammar as grammar  # noqa: E402


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


# Independent speech acts. Each group permutes the same masked slots with
# different speakers and discourse markers. No maps, item names or answer key.
DECLARATIONS = (
    (
        (
            "#N#", "the #N#", "hey, #N#", "that #N#", "just the #N#",
        ),
        (
            "who owns that", "is it expensive", "I saw it fall", "that was fantastic",
            "my sister owns one too", "what's that noise", "I don't think it's okay",
            "it was over there yesterday", "tell me its history", "how old is it", "have you used it",
            "is it safe to touch", "do you remember that", "it looks so good",
            "never seen anything like it", "is it edible", "would that work",
            "I meant the word, not the item", "first time seeing one", "oh it's still here",
        ),
    ),
    (
        (
            "#N#", "那个#N#", "这只#N#", "嗯,#N#", "哎呀,#N#",
        ),
        (
            "你知道放哪了吗", "几块钱啊", "是不是上次那个", "怎么还在", "有什么用啊", "听说很贵", "什么时候来的", "是不是坏了", "谁的", "我就是随口说说",
            "挺漂亮的", "我爸也有一个", "还挺有趣的哈", "看起来还不错", "那是什么材质", "能用几次", "一共有几个", "先不说这个了", "没见过这东西",
            "现在还能用吗",
        ),
    ),
)

REPORTS = (
    (
        (
            "she", "he", "my friend", "your colleague", "the guide", "the other person", "#A#",
        ),
        (
            " said i might ", " was going to ", " asked me to ", " didn't want to ", " likes to ",
            " offered to ", " taught me to ", " forgot to ", " didn't mean to ", " is about to ",
            " saw someone ", " showed me how to ", " remembered to ", " needs to ", " already tried to ",
            " always has to ", " is learning to ", " never wanted to ", " has to ", " tried to ",
        ),
        "#V# the #N#",
    ),
    (
        (
            "我", "同伴", "他", "路人", "队长", "#A#", "朋友",
        ),
        (
            "让别人", "问我能不能", "刚刚好像在", "之前说过要", "经常会", "总喜欢", "刚才还想", "原来打算", "下次准备", "最喜欢", "叫我去", "以前可会",
            "刚才在", "已经学会了", "开始学", "昨天学会了", "早就习惯", "告诉我要", "说过一定要", "从来没",
        ),
        "#V##N#",
    ),
)


def check_boundaries(patterns):
    from scene_prefilter import code, literals
    for expr, sample in [(r"\A(?:stop|hold)\Z", "stop"), (r"问\?", "问?"),
                         (r"有.+?吗", "有用吗"), (r"\Aab??cd\Z", "acd")]:
        require(re.search(expr, sample) and any(s in sample for s in literals(expr, command=True)),
                "Missing required command literal")
    for expr in (r"\A\Z", r"(?:a??|b?)", r"\x20", r"\w+?", r"(?=z)", r"[\?a]*", r"(?:a|)??"):
        require(not literals(expr, command=True), "Forced an optional or unsupported atom")
    raw = {name: grammar.expand(value) for name, value in grammar.PATTERNS.items()}
    default, buckets = grammar.command_index(raw)
    index = dict(buckets)
    seen = 0

    def non_command(phrase):
        nonlocal seen
        line = grammar.expand(phrase).lower()
        gate = default[:]
        for off in range(len(line)):
            for width in (1, 2, 3):
                for number in index.get(code(line[off:off + width]), ()):
                    gate[number] = 1
        matched = set()
        for number, (key, regex) in enumerate(patterns.items()):
            if regex.search(line):
                require(gate[number], "Prefilter lost " + key)
                matched.add(key)
        v, n = line.count("\ue000"), line.count("\ue001")
        for offer in (True, False):
            route = grammar.policy(v > 0, n > 0, v > 1, n > 1, offer, matched.__contains__)
            require(route.partition(":")[0] in ("none", "cancel", "clarify"), "Topic became choice " + phrase)
            seen += 1

    for names, questions in DECLARATIONS:
        for name, question in product(names, questions):
            non_command(name + (", " if question.isascii() else ",") + question)
    for subjects, reports, slots in REPORTS:
        for subject, report in product(subjects, reports):
            non_command(subject + report + slots)
    return seen


def check_clause_boundaries(patterns):
    # Add a final veto to each supported shape of an otherwise valid request.
    # Some of the results are reports, some are withdrawals. Neither is an
    # authorization, even if the text includes a correction and an active menu.
    english = ("could you #V# the #N#? i've never seen this", "let's #V# #N# and see if it works",
               "please #V# #N#, so i can go back", "i want #N#", "the #N# will do nicely",
               "#N#, if that's an option", "the #N# is what i want", "can i #V# the #N#",
               "#N#, sorry, #V# #N#")
    chinese = ("帮我把#N##V#", "我想#V##N#", "那我就选#N#", "给#N##V#,也许还有需要",
               "给#N##V#,免得下次忘了", "#N#是什么来着?#V#一下吧", "#N#,我说错了,再#V##N#")
    cases = (
        (english, (", ", ". ", " "),
         ("don't", "don't do it", "don't please", "cancel", "please don't", "just kidding", "i didn't mean it",
          "scrap that", "no more", "i take it back", "hang on", "wait a sec", "don't touch it", "no thanks",
          "let's not", "stop", "i'll do it", "not now", "scratch it", "only joking", "never mind", "leave it",
          "i changed my mind"),
         ("someone said ", "someone asked if ", "she says ", "she asked ", "she insists ", "she suggested ",
          "i heard ", "i wonder if ", "if ", "did you really say ", "never ", "i never said ", "they said ",
          "i asked them to ", "do not ")),
        (chinese, (",", ".", " "),
         ("我没说要你弄", "撤了", "我自己来", "算了", "取消", "你别做", "住手", "先别", "还是别了",
          "开玩笑的", "打住", "闹着玩呢", "我反悔了", "我是说着玩的", "等等", "别", "先搁着吧", "停",
          "不要了", "算啦", "不必了", "不必麻烦了", "没事了"),
         ("小明说", "假如", "有人说", "我说过吗", "千万不要", "他问", "你是不是说", "是否",
          "我不希望你", "如果", "他要", "他叫我", "我听说")),
    )
    count = 0
    for bodies, gaps, endings, leads in cases:
        phrases = [x + y + z for x, y, z in product(bodies, gaps, endings)]
        phrases += [lead + body for lead, body in product(leads, bodies)]
        for line in phrases:
            masked = grammar.expand(line)
            hit = lambda key: bool(patterns[key].search(masked))
            verbs, items = line.count("#V#"), line.count("#N#")
            for offered in (True, False):
                plan = grammar.policy(verbs > 0, items > 0, verbs > 1, items > 1, offered, hit)
                require(plan.split(":")[0] in {"none", "clarify", "cancel"}, "Leaked instruction " + line)
                count += 1
    return count


def main():
    # The test always verifies. Invoking this file cannot rewrite engine code.
    for path in (grammar.CS, grammar.GD):
        marker = "        // " if path == grammar.CS else "# "
        data = path.read_text("utf8")
        body = data.split(marker + "BEGIN command_grammar.py\n")[1].split(marker + "END command_grammar.py\n")[0]
        require(body == "\n".join(grammar.code(path == grammar.CS)) + "\n", "Stale " + str(path))
    checks = (ROOT / "godot/tests/command_cases.txt").read_text("utf-8").splitlines()
    rows = [row.split("|") for row in checks if row and not row.startswith("#")]
    require(len(rows) >= 275 and all(len(row) == 3 for row in rows), "Missing shared cases")
    require(len({(o, t) for o, _, t in rows}) == len(rows), "Duplicate development cases")
    require({label for _, label, _ in rows} == {"none", "cancel", "clarify", "scan/a", "scan/b", "paint/b"},
            "Missing route")
    strict = (ROOT / "godot/tests/command_strict_cases.txt").read_text("utf-8").splitlines()
    extra = [row.split("|") for row in strict if row and not row.startswith("#")]
    require(len(extra) == 192 and all(len(row) == 3 for row in extra), "Missing strict-reference cases")
    require(len({(o, t) for o, _, t in extra}) == len(extra), "Repeated strict-reference case")
    require({label for _, label, _ in extra} == {label for _, label, _ in rows}, "Missing strict route")
    discourse = (ROOT / "godot/tests/command_discourse_cases.txt").read_text("utf-8").splitlines()
    variants = [s.split("|") for s in discourse if s and not s.startswith("#")]
    require(len(variants) == 280 and all(len(row) == 3 for row in variants), "Missing discourse cases")
    require(len({(o, t) for o, _, t in variants}) == len(variants), "Duplicate discourse case")
    patterns = {k: re.compile(grammar.expand(v)) for k, v in grammar.PATTERNS.items()}
    require(next(iter(patterns)) == "halt", "Standalone stop must be the first pattern")
    count = check_boundaries(patterns) + check_clause_boundaries(patterns)
    for stem, prefix, tail in product(
        ("#V# #N#", "#N#", "#V# #N#, #V# #N#", "#V# the nearest #N#"),
        ("he said ", "假设你", "someone asked ", "next time ", "有人说", "why would you ", "怎么", "要是", "if "),
        ("", " please", "?", "吧", ", don't", ", not #N#", " instead"),
    ):
        text = grammar.expand(prefix + stem + tail)
        hit = lambda key: bool(patterns[key].search(text))
        for allowed in (False, True):
            v, n = text.count("\ue000"), text.count("\ue001")
            pick = grammar.policy(v > 0, n > 0, v > 1, n > 1, allowed, hit)
            require(pick.split(":")[0] in {"none", "cancel", "clarify"}, "Unsafe indirect slot combination")
            count += 1
    # A short negative tail must invalidate both an explicit verb and an
    # inherited offer. A descriptive lead-in can never promote itself to a
    # request just because all objects in its example are available.
    endings = (
        (("#V# the #N#", "please #V# #N#", "can you #V# the nearest #N#"),
         ("never mind", "don't do that", "except don't", "just kidding",
          "cancel that", "i take that back", "stop", "leave it alone")),
        (("#V##N#", "给我#V#左边的#N#", "帮我把#N##V#"),
         ("取消", "别碰了", "我来就好", "别做了", "当我没说", "说着玩的", "停手", "够了")),
    )
    for subjects, refusals in endings:
        for subject, refusal in product(subjects, refusals):
            text = grammar.expand(subject + ", " + refusal)
            hit = lambda key: bool(patterns[key].search(text))
            for offer in (False, True):
                result = grammar.policy(True, True, False, False, offer, hit)
                require(result.startswith("cancel:"), "Lost withdrawal " + subject + " " + refusal)
                count += 1
    # The same veto must still win after a noun, a spatial description,
    # a polite request or an explicit correction. A space approximates
    # transcripts with missing punctuation. Development only.
    contexts = (
        (("#V##N#", "请帮我#V##N#", "#N#", "#N#,改成#N#", "#V##N#,不对,是#N#",
          "右边那只", "#V#离你近的那只", "给#N##V#"),
         ("算啦先别弄", "不对,还是算了", "不,先停一停", "等下,别动了", "先不要了",
          "我自己来就行", "哎等会,取消", "我要撤回", "哎呀没事了", "停,刚才说的当我没说",
          "别了我改主意了", "我反悔了", "等会儿,不用啦", "停停停", "不急,先放那吧",
          "先停吧", "别动,不要了", "算了啊", "撤销刚才的", "打住吧"), (",", ".", " ")),
        (("#V# the #N#", "would you please #V# the #N#", "#N#", "#N#, actually #N#",
          "#V# the #N#, sorry, i meant #N#", "the one on the right", "#V# the one nearest you",
          "#V# the #N#"),
         ("oh, never mind", "wait, don't", "nah skip that", "hang on a sec", "nope, all good",
          "i changed my mind", "i take it back", "just leave it be", "no, no, leave it alone",
          "hold on, stop", "cancel please", "scratch the last bit", "on second thought, no",
          "nevermind, i'll do it myself", "forget i said anything", "ignore me, it's fine",
          "just stop for now", "wait up", "not now, thanks", "actually don't do that"), (", ", ". ", " ")),
    )
    for subjects, vetoes, separators in contexts:
        for subject, separator, veto in product(subjects, separators, vetoes):
            text = grammar.expand(subject + separator + veto)
            hit = lambda key: bool(patterns[key].search(text))
            v, n = text.count("\ue000"), text.count("\ue001")
            route = grammar.policy(v > 0, n > 0, v > 1, n > 1, True, hit)
            require(route.startswith("cancel:"), "Retained a proposal after a veto " + subject + separator + veto)
            count += 1
    print(f"Shared command guards verified, {len(rows)} base and {len(extra)} strict, {len(variants)} discourse cases, {count} controls.")


if __name__ == "__main__":
    main()
