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
    require(len(variants) == 228 and all(len(row) == 3 for row in variants), "Missing discourse cases")
    require(len({(o, t) for o, _, t in variants}) == len(variants), "Duplicate discourse case")
    patterns = {k: re.compile(grammar.expand(v)) for k, v in grammar.PATTERNS.items()}
    require(next(iter(patterns)) == "halt", "Standalone stop must be the first pattern")
    count = 0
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
