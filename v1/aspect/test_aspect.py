"""Independent Chinese expression tests using the real command lifecycle.

Run with --developer <assembled Developer folder> and optionally --engine
<Godot console> and --editor <Unity editor>. These are development cases.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def cases():
    scenes, tests = [], []

    def scene(key, names, verbs):
        items = [{"id": f"{key}{i}", "label": label, "names": [label, "器物"],
                  "generation": i + 1, "verbs": list(verbs), "distance": 3.0 + i,
                  "player_distance": 1.0 + i, "horizontal": -1.0 + i, "alignment": 0.93 - i*.2}
                 for i, label in enumerate(names)]
        view = {"id": key, "actor": "keeper", "addresses": ["小陶"], "verbs": verbs,
                "items": items, "public_nouns": [*names, "器物", "青玉罐"]}
        scenes.append(view)
        return view

    def add(key, phrase, op="", item=0, seed="", tag="pair", prior=""):
        tests.append([key, "zh", phrase, prior, seed, "preview" if op else "hold",
                      op, key+str(item) if op else "", tag])

    def pair(key, positive, op, negative, item=0, seed=""):
        add(key, positive, op, item, seed)
        add(key, negative, seed=seed)

    scene("a", ["青瓷瓶", "白瓷盘"], {
        "a1": ["装盒"], "a2": ["看一看"], "a3": ["上釉"], "a4": ["检查"],
        "a5": ["封口"], "a6": ["拉回来"], "a7": ["让它平稳"], "a8": ["来一轮"],
    })
    pair("a", "给青瓷瓶装个盒吧。", "a1", "别给青瓷瓶装个盒。")
    pair("a", "请给白瓷盘装一个盒。", "a1", "如果我让你给白瓷盘装一个盒呢？", 1)
    pair("a", "帮我看一下青瓷瓶。", "a2", "你以为我让你看一下青瓷瓶吗？")
    pair("a", "看看白瓷盘吧。", "a2", "有人说“看看白瓷盘吧”。", 1)
    pair("a", "小陶，青瓷瓶上个釉。", "a3", "小陶，青瓷瓶上个釉，等我同意再做。")
    pair("a", "诶，白瓷盘做个检查。", "a4", "诶，白瓷盘做个检查，先别动。", 1)
    pair("a", "白瓷盘检查检查。", "a4", "我刚让他给白瓷盘检查检查。", 1)
    pair("a", "帮我封青瓷瓶的口。", "a5", "他让我封青瓷瓶的口。")
    pair("a", "把白瓷盘拉回来。", "a6", "把白瓷盘拉回去。", 1)
    pair("a", "请拉青瓷瓶回来。", "a6", "请拉青瓷瓶回去。")
    pair("a", "请让白瓷盘平稳一下。", "a7", "请让白瓷盘平稳一下，算了。", 1)
    pair("a", "现在来轮青瓷瓶。", "a8", "等我回来后再来轮青瓷瓶。")
    pair("a", "看一下白瓷盘，不对，应该是青瓷瓶。", "a2",
         "看一下白瓷盘，不对，青瓷瓶也不要了。")
    pair("a", "青瓷瓶记得装盒，别划着手。", "a1", "青瓷瓶记得装盒，别装了。")
    pair("a", "青瓷瓶记得装盒，别碰伤手。", "a1", "青瓷瓶记得装盒，别碰它。")
    seed = "请检查青瓷瓶。"
    pair("a", "慢着，改成给它装个盒吧。", "a1", "慢着，别给它装个盒。", seed=seed)
    pair("a", "先给它装个盒吧。", "a1", "先给它装个盒吧，等我发话。", seed=seed)
    pair("a", "先给它做个检查就成。", "a4", "他说先给它做个检查就成。", seed="请给青瓷瓶装盒。")

    # Exchange both labels and keys. No classifier, direction or result
    # word can independently identify an action or an object.
    scene("b", ["船模", "风车"], {
        "b1": ["装箱"], "b2": ["擦一擦"], "b3": ["打蜡"], "b4": ["清洗"],
        "b5": ["贴标签"], "b6": ["拖过去"], "b7": ["修边"], "b8": ["开一局"],
    })
    pair("b", "帮我给船模装个箱。", "b1", "帮我给船模装个盒。")
    pair("b", "先擦一下风车。", "b2", "你不会想让我先擦一下风车吧？", 1)
    pair("b", "船模打下蜡吧。", "b3", "你刚才给船模打下蜡了吗？")
    pair("b", "给风车清洗一下。", "b4", "我想知道能不能给风车清洗一下。", 1)
    pair("b", "风车少个标签，帮我贴上。", "b5", "风车少个标签，不用贴上。", 1)
    pair("b", "船模的标签给它贴上。", "b5", "船模的牌子给它贴上。")
    pair("b", "请拖船模过去。", "b6", "请拖船模过来。")
    pair("b", "风车的边都乱了，帮我修一下。", "b7", "风车的边都乱了，不用修一下。", 1)
    pair("b", "现在开局风车。", "b8", "现在开局风车，取消。", 1)
    pair("b", "给船模把标签贴上。", "b5", "给船模把标签扔掉。")
    pair("b", "给船模贴张标签。", "b5", "给船模贴张标签，等我确认。")
    pair("b", "请擦一擦风车。", "b2", "刚才有人说请擦一擦风车。", 1)
    pair("b", "我改主意了，去修船模的边。", "b7", "我改主意了，先别修船模的边。")

    for phrase in ("给青玉罐装个盒吧。", "给器物装个盒吧。", "做个检查吧。", "给它装个盒。", "如果给青瓷瓶装个盒。",
                   "听说给青瓷瓶装个盒。", "我没说给青瓷瓶装个盒。", "为什么要给青瓷瓶装个盒？",
                   "给青瓷瓶装个盒？", "你敢给青瓷瓶装个盒？", "给青瓷瓶装个盒，先等等。",
                   "青瓷瓶装个盒还是白瓷盘装个盒？", "请把‘给青瓷瓶装个盒’翻译成英文。"):
        add("a", phrase, tag="missing_or_unsafe")
    for phrase in ("慢着，等我指令再给它装个盒。", "慢着，改成给它装个盒吧，别执行。",
                   "慢着，改成给它装个盒吧？", "我没说改成给它装个盒。", "等会儿，先别给它装个盒。"):
        add("a", phrase, seed=seed, tag="unsafe_followup")
    for phrase in ("你敢把白瓷盘拉回来？", "你怎么敢给青瓷瓶装个盒？", "你凭什么给青瓷瓶装个盒？",
                   "我问他能不能把白瓷盘拉回来。", "我只是在问帮我封青瓷瓶的口。",
                   "别人让你给白瓷盘做个检查。", "我想知道能不能把青瓷瓶拉回来。"):
        add("a", phrase, tag="indirect")
    for phrase in ("我只是在问先给它做个检查就成。", "你敢先给它装个盒？",
                   "我想知道能不能先给它做个检查。"):
        add("a", phrase, seed=seed, tag="indirect_followup")

    # An unavailable or conflicting binding must survive neither deletion
    # nor a change in the order of the action table.
    blocked = scene("c", ["金壶", "银壶"], {"c1": ["装箱"], "c2": ["检查"]})
    blocked["items"][0]["verbs"] = ["c2"]
    pair("c", "给银壶装个箱吧。", "c1", "给金壶装个箱吧。", 1)
    for key, entries in (("d", {"m": ["装箱"], "n": ["装箱"]}),
                         ("e", {"n": ["装箱"], "m": ["装箱"]}),
                         ("f", {"m": ["擦一擦"], "n": ["擦擦"]}),
                         ("g", {"m": ["装箱"], "n": ["装"]})):
        scene(key, ["木偶", "布偶"], entries)
        add(key, "帮我擦一下木偶。" if key == "f" else "帮我给木偶装个箱。", tag="collision")
    shared = scene("h", ["青篓", "竹篓"], {"m": ["装箱"]})
    shared["public_nouns"].append("装箱")
    add("h", "帮我给青篓装个箱。", tag="homograph")
    add("a", "给青瓷瓶装个盒吧。", prior="a4", tag="different_offer")
    vocative = scene("i", ["金球", "玻璃球"], {"m": ["装箱"]})
    vocative["addresses"].append("装箱")
    add("i", "给金球装个箱吧。", tag="address_collision")
    scene("j", ["松木板", "木凳"], {"j1": ["装个箱"], "j2": ["钻一下孔"]})
    pair("j", "给松木板装箱。", "j1", "谁让你给松木板装箱？")
    pair("j", "给木凳装一个箱。", "j1", "给木凳装一个箱，等通知。", 1)
    pair("j", "请给木凳钻孔。", "j2", "如果给木凳钻孔会怎么样？", 1)
    pair("j", "帮我给松木板钻下孔。", "j2", "我没让你给松木板钻下孔。")
    return scenes, tests


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--developer", type=Path, required=True)
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--editor", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(HERE.parent))
    from history import grade, match, non_timing_digest
    from regression import tools
    scenes, tests = cases()
    modes = ("passive", "all", "lost_ack")
    hosts = ["dotnet"] + (["godot"] if args.engine else []) + (["unity"] if args.editor else [])
    digests = set()
    errors = []
    with tools(args.developer.resolve(strict=True)) as (_, files, follow):
        with follow.runner(files, dialogue=True) as runner:
            data = follow.payload(runner, scenes, [row[:5] for row in tests], modes)
            for host in hosts:
                trace = runner.launch(host, data, args.engine, args.editor)
                groups = [t[-1] for t in tests]
                summary = grade(trace, tests, groups, modes)
                digests.add(non_timing_digest(trace["rows"]))
                for i, result in enumerate(trace["rows"]):
                    case = tests[i % len(tests)]
                    if not match(result, case) or bool(case[4]) != result["reserved"]:
                        errors.append((host, i, case[2], result["route"], result["reason"]))
                for report in summary:
                    if any(report.get(k, 0) for k in ("gate", "wrongWrite", "timeout", "different")):
                        errors.append((host, report))
                print(host, len(tests), "cases", len(modes), "schedules", summary[0]["p95us"], "us p95")
    if errors or len(digests) != 1:
        raise SystemExit(f"{len(errors)} errors, {len(digests)} distinct outcomes. {errors[:10]}")


if __name__ == "__main__":
    main()
