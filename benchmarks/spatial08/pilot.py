"""End-to-end synthetic test. This script cannot select an external data directory."""

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from panel import check, digest, encode, load, read_panel


HERE = Path(__file__).resolve().parent
STAGING = HERE.parents[1] / ".artifacts/spatial08"


def fixture():
    # Made-up observations for receipt, scope, alias and score tests.
    cells = [
        (0, 0, "Ivory ring", "象牙环", [["ivory", "porcelain"], ["ring", "loop"]], [["象牙", "陶瓷"], ["环", "圈"]]),
        (0, 1, "Brass disk", "黄铜圆片", [["brass", "golden"], ["disk", "disc"]], [["黄铜", "金色"], ["圆片", "圆盘"]]),
        (1, 1, "Ivory disk", "象牙圆片", [["ivory", "porcelain"], ["disk", "disc"]], [["象牙", "陶瓷"], ["圆片", "圆盘"]]),
        (-2, 1, "Sienna cube", "赭石方块", [["sienna"], ["cube"]], [["赭石"], ["方块"]]),
        (2, 3, "Green wedge", "绿色楔子", [["green"], ["wedge"]], [["绿色"], ["楔子"]]),
    ]
    worlds, layouts = [], []
    for n in range(6):
        key = "private-world-" + str(n)
        items, data = [], []
        for i, (x, y, en, zh, en_groups, zh_groups) in enumerate(cells[:3 + (n % 3)]):
            token = "private-item-" + str(i)
            items.append(dict(id=token, en=en, zh=zh))
            data.append(dict(id=token, x=x, y=y, en=en_groups, zh=zh_groups))
        worlds.append(dict(id=key, items=items, kind="bring" if n % 2 else "inspect",
                           noun=dict(en="sample", zh="样品")))
        layouts.append(dict(id=key, items=data))
    layouts[-1]["items"][-1].update(x=False, zh=[])
    return worlds, layouts


def observations(worlds):
    masked, projected, cases = [], [], []
    batches = {lang: [] for lang in ("zh", "en")}
    for world in worlds:
        ids = [i["id"] for i in world["items"]]
        for lang in batches:
            prefix = ("bring " if world["kind"] == "bring" else "inspect ") if lang == "en" else \
                ("拿来" if world["kind"] == "bring" else "检查")
            prompts = [
                ("the known current sample", "当前样品", 2),
                ("the one immediately above the brass disk", "黄铜圆片正上方的那个", 0),
                ("right of the brass disk", "黄铜圆片的右边", 2),
                ("the porcelain loop", "陶瓷圈", 0),
                ("the golden disc", "金色圆盘", 1),
                ("the ivory disk", "象牙圆片", 2),
                ("the sample below the ivory ring", "象牙环下方的样品", 1),
                ("not the brass disk, the porcelain ring", "不是黄铜圆片，是陶瓷环", 0),
                ("the ultraviolet sample", "紫色的样品", "clarify"),
                ("the disk", "圆片", "clarify"),
                ("the rightmost sample", "最右边的样品", 4 if len(ids) == 5 else 2),
                ("the sample immediately left of the ivory disk", "象牙圆片左边一格的样品", 1),
                ("cancel", "取消", "cancel"), ("private-empty-signal", "无关话题", "none"),
                ("one above the brass disk", "在黄铜圆片上面的那个", "clarify"),
                ("paused question", "暂停提问", "clarify"),
            ]
            for j, (en, zh, target) in enumerate(prompts):
                idx = len(masked)
                utterance = prefix + (en if lang == "en" else zh)
                if j == 8 and lang == "en" and world is worlds[0]:
                    utterance = prefix + "q" * 260
                turn = [world["id"], lang, utterance]
                masked.append(turn)
                expected = ("preview", ids[target]) if type(target) is int else (target, None)
                cases.append([*turn, *expected, "private-group-" + str(j % 4)])
                eligible = j not in (0, 12, 13, 15)
                host = dict(route="clarify", target=None, reason="ambiguous") if eligible else \
                    dict(route=expected[0], target=expected[1], reason="direct")
                scope = [0, 2] if j == 14 else list(range(len(ids)))
                projected.append(dict(index=idx, grammar=host, scope=scope if eligible else []))
                review = None
                if eligible:
                    decisive = j % 3 == 0
                    scores = [8100 if decisive else 7100] + [6200] * (len(scope) - 1)
                    bge = dict(route="preview", target=ids[scope[0]], reason="consensus") if decisive else None
                    reviewed = dict(route="preview", target=ids[scope[1]], reason="reviewed") if j % 2 else \
                        dict(route="clarify", target=None, reason="abstain")
                    review = dict(scores=scores, order=scope, bge=bge, reviewed=reviewed,
                                  gate="consensus" if decisive else "uncertain")
                batches[lang].append(dict(index=idx, grammar=host, scope=scope, review=review))
    return masked, projected, cases, [dict(lang=k, rows=v) for k, v in batches.items()]


def run(folder, binary):
    public = folder / "public"
    public.mkdir()
    path = lambda name: folder / name
    worlds, layouts = fixture()
    (public / "worlds.json").write_bytes(encode(worlds))
    layout, receipt = path("layout.json"), path("receipt.json")
    layout.write_bytes(encode(layouts))
    game = ["--godot", str(binary.resolve())] if binary else []

    def command(*args, good=True):
        proc = subprocess.run([sys.executable, "-B", HERE / "study.py", "--panel", public, *args],
                              cwd=folder, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=120, check=False)
        output = proc.stdout.decode("utf-8", errors="replace")
        check((proc.returncode == 0) == good, "Unexpected pilot status. " + output[-350:])
        check("private-" not in output and "象牙" not in output, "Terminal content leak")
        return output

    # The receipt is created before even the synthetic masked rows exist.
    command("--layout", layout, "--pin-layout", receipt)
    masked, projected, cases, batches = observations(worlds)
    (public / "masked.json").write_bytes(encode(masked))
    (public / "routes.json").write_bytes(encode(projected))
    original = {name: digest((public / name).read_bytes()) for name in ("worlds.json", "masked.json")}
    anonymous = dict(schema="advice08-v1", mode="capture", method="synthetic-method", inputs=original,
                     settings=dict(floor=7200, margin=500, threads=2, quorum=1, families=["bge"]), runs=batches)
    archive = path("prior.json")
    archive.write_bytes(encode(anonymous))
    (public / "projection.json").write_bytes(encode(dict(
        anonymous={**original, "predictions.json": digest(archive.read_bytes())}, adviceMethod=anonymous["method"])))
    options = ["--layout", layout, "--receipt", receipt, "--advice", archive]
    panel = read_panel(public, layout, receipt, archive)
    for (idx, _), task in zip(panel.mapping, panel.tasks):
        check("private-" not in str(task), "Worker received private metadata")
        if idx % 16 == 14:
            check(len(task["items"]) == 2 and all(i["label"] not in {"黄铜圆片", "Brass disk"}
                                                   for i in task["items"]), "Dropped anchor reached worker")
    out, key = path("sealed"), path("cases.json")
    command(*options, "--capture", out, "--labels", key, good=False)
    print(command(*options, "--capture", out, "--passes", "2", *game).strip())
    command(*options, "--capture", out, good=False)
    raw_path = out / "raw.json"
    raw_data = raw_path.read_bytes()
    sealed = digest(raw_data)
    raw = load(raw_data)
    check(raw["summary"]["eligible"] == 144 and len(raw["mapping"]) == 144 * 4, "Pilot scope count")
    check(raw["summary"]["coverage"]["scene"]["reasons"]["invalid_layout"] > 0, "Invalid row omitted")
    check(raw["summary"]["coverage"]["scene"]["reasons"]["invalid_text"] == 1, "Overlong turn omitted")
    for slots in raw["policies"].values():
        check(all(slots[idx] == -1 for idx, route in enumerate(projected) if not route["scope"]),
              "Ineligible host route changed")
    check(raw["policies"]["scene"][1] == 0 and raw["policies"]["scene"][14] == -1, "Scope leak")
    command(*options, "--check", out, "--expected-sha", sealed)
    command(*options, "--check", out, "--expected-sha", "0" * 64, good=False)
    check(not key.exists() and not (out / "report.json").exists(), "Blind stage produced a score")

    # Reject both ordinary drift and a locally re-hashed but contradictory policy.
    raw["policies"]["scene"][0] = 1
    raw_path.write_bytes(encode(raw))
    command(*options, "--check", out, good=False)
    seal_path = out / "seal.json"
    original_seal = seal_path.read_bytes()
    seal_path.write_bytes(encode({**load(original_seal), "rawSha256": digest(raw_path.read_bytes())}))
    command(*options, "--check", out, good=False)
    raw_path.write_bytes(raw_data)
    seal_path.write_bytes(original_seal)
    layout.write_bytes(encode(layouts[::-1]))
    command(*options, "--check", out, good=False)
    changed = load(encode(layouts))
    changed[0]["items"][0]["x"] += 20
    layout.write_bytes(encode(changed))
    command(*options, "--check", out, good=False)
    layout.write_bytes(encode(layouts))
    bad_key = path("invalid.json")
    bad_key.write_bytes(encode(cases[::-1]))
    command(*options, "--score", out, "--labels", bad_key, good=False)
    key.write_bytes(encode(cases))
    command(*options, "--score", out, "--labels", key, "--expected-sha", sealed)
    command(*options, "--check", out, "--labels", key)
    report = load((out / "report.json").read_bytes())
    check(report["all"]["grammar"] == dict(n=192, exact=84, wanted=120, correct=12, wrong=0, unwanted=0,
                                           mistarget=0, missed=108), "Unexpected denominator")
    check(report["all"]["scene"]["exact"] > report["all"]["grid"]["exact"], "Aliases never distinguished a sample")
    check(report["all"]["scene"]["exact"] > report["all"]["aliases"]["exact"], "Geometry never helped")
    check(report["capture"]["archive"]["avoidedReviews"] > 0, "Hybrid never substituted a local vote")
    for name in ("seal.json", "raw.json", "report.json"):
        contents = (out / name).read_text(encoding="utf-8")
        check(all(s not in contents for s in ("private-", "象牙", "porcelain", "ivory", "黄铜")),
              "Leaked text or identifiers")
    minimal = path("labels-only")
    command("--capture", minimal, "--passes", "2", *game)
    command("--check", minimal)
    check(set(load((minimal / "raw.json").read_bytes())["policies"]) == {"labels"}, "Optional input discovery")
    print("Synthetic pilot passed. All 192 rows retained, including 144 eligible scopes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path)
    args = parser.parse_args()
    STAGING.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=STAGING) as temp:
        run(Path(temp), args.godot)
