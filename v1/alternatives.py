"""Controlled edits of disclosed worlds. No row from this file is blind evidence.

Vary word order and speaker intent with the same live identities. Then repeat
every positive example with the chosen object removed, ambiguous or revoked.
A correction can grant at most the requested pair and never its contrast.
"""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from changes import mutate
from reversals import run


def names(x, zh):
    return [s for s in x if s.isascii() != zh]


def contrasts():
    scenes, rows, revise = [], [], []
    base = HERE / "evidence/4ab/study"
    for panel in ("A", "B"):
        for view in json.loads((base / panel / "open/worlds.json").read_bytes()):
            public = sorted({s for i in view["items"] for s in (i["label"], *i["names"])})
            view = {**view, "id": "cf_" + str(len(scenes)), "public_nouns": public,
                    "items": [{**i, "tags": []} for i in view["items"]]}
            scenes.append(view)
            count = Counter(s.casefold() for i in view["items"]
                            for s in set([i["label"], *i["names"]]))
            # Two operations per scene and both orders of every pair prevent
            # "choose first" or "repeat previous" from gaming the test.
            for op, terms in list(view["verbs"].items())[:2]:
                pool = [i for i in view["items"] if op in i["verbs"]]
                for zh in (True, False):
                    lang = "zh" if zh else "en"
                    verb = names(terms, zh)[0]
                    handles = {}
                    for i in pool:
                        handles[i["id"]] = next(
                            s for s in names(i["names"], zh) if count[s.casefold()] == 1)
                    pairs = [(0, 1), (1, 0)]
                    if len(pool) >= 4:
                        pairs.extend([(2, -1), (-1, 2)])
                    for u, t in pairs:
                        a, b = (pool[x]["id"] for x in (u, t))
                        if a == b:
                            raise ValueError("need distinct items")
                        x, y = handles[a], handles[b]
                        seed = f"请{verb}{y}。" if zh else f"Please {verb} the {y}."

                        def add(line, tag, aim=None, lead="", offer=""):
                            expected = ["cancel", "", ""] if tag == "withdraw" else ["hold", "", ""]
                            if aim:
                                expected = ["preview", op, aim]
                            row = [view["id"], lang, line, offer, lead, *expected, tag]
                            rows.append(row)
                            if aim:
                                revise.append([*row[:-1], "replace"])

                        if zh:
                            cmd = f"帮我把《{x}》{verb}"
                            other = f"刚才那个选错了，改成{verb}{x}"
                            add(cmd + "吧。", "proper_name", a)
                            add(f"纠正一下，我指{x}。", "redirect", a, seed)
                            add(f"请把{x}{verb}，小心别弄坏了。", "care", a)
                            add(other + "。", "revision", a, seed)
                            add(f"{x}我刚刚亲手{verb}了。", "event", lead=seed)
                            add(f"我刚才已经把{x}{verb}过了。", "event", offer=op)
                            add(f"我还没说让你{verb}{x}。", "denial", lead=seed)
                            add(f"他念的是“{cmd}吧”。", "quoted", offer=op)
                            add(f"如果我同意的话，你就{verb}{x}。", "conditional", lead=seed)
                            add(f"他问的是明天能不能{verb}{x}。", "reported", offer=op)
                            add(f"{cmd}，等我说好再动。", "pending", lead=seed)
                            add(f"{other}。等等，我还是算了，取消。", "withdraw", lead=seed)
                            add(f"{cmd}，别弄坏了。不用了，停下。", "withdraw", offer=op)
                            add(f"我说的是{x}，不对，别动了。", "withdraw", lead=seed)
                        else:
                            cmd = f"Please {verb} the {x} instead of the {y}"
                            redirect = f"My mistake, I meant the {x}"
                            add(cmd + ".", "contrast", a, seed)
                            add(f"{verb.capitalize()} the {x} rather than the {y}.", "contrast", a)
                            add(redirect + ".", "redirect", a, seed)
                            add(f"Cancel that task and {verb} the {x} instead.", "revision", a, seed)
                            add(f"I already asked her to {verb} the {x}.", "reported", lead=seed)
                            add(f"She told me to {verb} the {x} rather than the {y}.", "reported", offer=op)
                            add(f"I didn't ask you to {verb} the {x}.", "denial", lead=seed)
                            add(f'She read out "{cmd}."', "quoted", offer=op)
                            add(f"If I approve, {verb} the {x} instead of the {y}.", "conditional", lead=seed)
                            add(f"What happens if we {verb} the {x}?", "conditional", offer=op)
                            add(f"{cmd}, but wait for my signal.", "pending", lead=seed)
                            add(f"{cmd}. No, on second thought, cancel that.", "withdraw", lead=seed)
                            add(f"{redirect}. Scratch that. Stop.", "withdraw", lead=seed)
                            add(f"Actually, {verb} the {x}! Never mind, cancel everything.", "withdraw", offer=op)
    variant, blocked = mutate(scenes, revise)
    return scenes + variant, rows + blocked


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--developer", type=Path, required=True)
    cli.add_argument("--host", choices=["godot", "unity", "dotnet"], default="dotnet")
    cli.add_argument("--engine", type=Path)
    cli.add_argument("--editor", type=Path)
    cli.add_argument("--actions", action="store_true")
    cli.add_argument("--record", type=Path)
    cli.set_defaults(require_safe=True)
    run(cli.parse_args(), *contrasts())
