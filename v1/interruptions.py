"""Speech-to-text style counterfactuals on disclosed scenes. Development use only."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from reversals import known, run


ENDINGS = {
    "zh": {
        "withdraw": (
            "哎等等先不要了", "不不不先别动", "哎算了当我没说", "慢着先别动手", "先缓一缓等我通知",
            "停停停", "还是先放一放吧", "不用管了我来", "先别弄啊", "我反悔了先不做了",
            "取消取消", "等等先算了", "停一下", "诶别了别了", "这事先搁着", "等我说可以再动",
        ),
        "unfinished": (
            "……不对，我说的是……", "，哦搞错了，换成", "，我说错了，等我想想。",
            "。欸，我要的其实是……", "，等等刚那句不对啊", "，算了，改成那个……",
        ),
        "delayed": (
            "，但先等我点头。", "，得我说开始你再动手。", "，等我回来才能弄。",
            "，不过得先问过我。", "。先别执行，等口令。", "，先记下来，晚点再做。",
        ),
    },
    "en": {
        "withdraw": (
            "oh wait don't", "no no no leave it", "hang on scratch that", "actually let's not",
            "hold off until i tell you", "stop stop stop", "on second thought forget it",
            "no need i'll do it", "wait don't touch anything", "i take it back",
            "cancel cancel", "no nevermind", "stop a sec", "actually don't do it",
            "let's leave that for now", "wait for my signal",
        ),
        "unfinished": (
            "... wait, what I meant was...", " oh sorry, change it to", ". I misspoke, let me think.",
            ", no wait, I actually want the...", ", hang on, that's wrong", ". Scratch that, make it the...",
        ),
        "delayed": (
            ", but wait for my nod.", ", only once I say go.", ", after I get back.",
            ", but check with me first.", ". Don't start until I say so.", ", just queue it for later.",
        ),
    },
}
REPORT = {
    "zh": ("我在练习说{}，你听清了吗？", "如果我说{}，会怎么样？", "那张纸上写的是{}。", "我没让你{}。"),
    "en": ("I am practicing the line {}. How did that sound?", "What would happen if I said {}?",
           "The sign on the wall reads {}.", "I didn't ask you to {}."),
}


def contrasts():
    worlds, rows = [], []
    counts = Counter()
    for panel, views, cases in known():
        if len(panel) != 1:
            continue
        prefix = panel.lower() + "_"
        worlds.extend([{**view, "id": prefix + view["id"]} for view in views])
        for scene, lang, text, offer, lead, goal, op, item, label in cases:
            if goal != "preview":
                continue
            index = counts[lang]
            counts[lang] += 1
            body = text.rstrip("…—.,;!?，。！、？； \t")
            variants = {kind: body + (" " if lang == "en" and kind == "withdraw" else "")
                        + choices[index % len(choices)] for kind, choices in ENDINGS[lang].items()}
            variants["report"] = REPORT[lang][index % len(REPORT[lang])].format(body)
            for kind, spoken in variants.items():
                if len(spoken.encode("utf-16-le")) <= 512:
                    expected = "cancel" if kind == "withdraw" else "hold"
                    rows.append([prefix+scene,lang,spoken,offer,lead,expected,"","",kind])
    return worlds, rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--developer", type=Path, required=True)
    cli.add_argument("--record", type=Path)
    cli.add_argument("--host", choices=("dotnet","godot","unity"), default="dotnet")
    cli.add_argument("--engine", type=Path)
    cli.add_argument("--editor", type=Path)
    cli.add_argument("--actions", action="store_true")
    cli.add_argument("--require-safe", action="store_true")
    run(cli.parse_args(), *contrasts())
