"""Run synthetic scene-reference checks in isolated, offline .NET and Godot projects."""
import argparse
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NOUNS = ["tile", "sample", "方块", "样本"]
PREFIXES = ["inspect", "please inspect", "point to", "请检查", "标出"]


def cell(x, y, *groups):
    return dict(x=x, y=y, features=[g.split("|") for g in groups])


BOARD = [
    cell(-1, -1, "ivy|常春藤", "blue|蓝|蓝色", "circle|round|圆形", "etched|刻纹"),
    cell(0, -1, "fern|蕨叶", "blue|蓝|蓝色", "square|方形", "plain|素面"),
    cell(1, -1, "moss|青苔", "red|红|红色", "square|方形", "etched|刻纹"),
    cell(0, 0, "reed|芦苇", "green|绿色", "triangle|三角形", "plain|素面"),
    cell(1, 0, "dune|沙丘", "red|红|红色", "circle|round|圆形", "plain|素面"),
    cell(0, 1, "pearl|珍珠", "yellow|黄色", "triangle|三角形", "striped|条纹"),
    cell(-1, 0, "jet|墨玉", "yellow|黄色", "circle|round|圆形", "etched|刻纹"),
    cell(2, 2, "lake|湖水", "grey|gray|slate grey|灰色", "circle|round|圆形", "etched|刻纹"),
]


def scenarios():
    cases, expected = [], []

    def add(text, answer, rows=BOARD, nouns=NOUNS, prefixes=PREFIXES, evidence=False, anchors=False):
        for reverse in (False, True):
            order = rows[::-1] if reverse else rows
            cases.append(dict(text=text, rows=[dict(row, rank=i + 1) for i, row in enumerate(order)],
                              nouns=nouns, prefixes=prefixes, evidence=evidence, anchors=anchors))
            if isinstance(answer, int):
                expected.append((len(rows) - answer - 1 if reverse else answer, "match"))
            else:
                expected.append((-1, answer))

    for phrase, answer in [
        ("inspect the one immediately above the reed", 1), ("请检查芦苇正上方的那个", 1),
        ("Please INSPECT the blue and square tile!", 1), ("蓝色且方形的样本", 1),
        ("point to the red, etched square", 2), ("标出红色和圆形的方块。", 4),
        ("slate grey", 7), ("灰色的那个", 7), ("  GRAY  ", 7),
        ("blue", "ambiguous"), ("plain triangle", 3), ("red and triangle", "no_match"),
        ("purple square", "unknown_word"), ("绿色的六边形", "unknown_word"),
        ("redwood", "unknown_word"), ("red or blue", "unknown_word"),
        ("one", "incomplete"), ("inspect", "incomplete"), ("tile", "incomplete"),
        ("and red", "incomplete"), ("red and", "incomplete"), ("blue and and square", "incomplete"),
        ("inspect red, no, the green tile", 3), ("红色，不对，蓝色的方形", 1),
        ("the ivy — I mean the fern", 1), ("the reed instead of the moss", 3),
        ("not the red one, the blue square", 1), ("不是红色的，而是绿色的", 3),
        ("not red but green", 3), ("不要红色，要绿色", 3), ("green, not red", 3),
        ("red, actually inspect the green tile", 3), ("inspect green, no, red", "ambiguous"),
        ("red, no", "incomplete"), ("不要红色", "incomplete"), ("not red", "incomplete"),
        ("red, no green", "incomplete"), ("red no green", "incomplete"),
        ("A blue square", 1), ("the blue tile with the etched circle", 0),
        ("带有条纹的三角形", 5), ("the green tile with", "incomplete"),
        ("red, no, the violet tile", "unknown_word"), ("不是红色，是红色的圆形", "conflict"),
        ("not the green one, green", "conflict"), ("blue, no, red, no, green", "incomplete"),
        ("above the reed", 1), ("left of the reed", 6), ("在芦苇右边的那个", 4),
        ("the tile to the left of the green triangle", 6), ("one below the reed", 5),
        ("芦苇的下面一格", 5), ("right of ivy", "ambiguous"), ("one step right of ivy", 1),
        ("left of the moss", "ambiguous"), ("青苔左边一格的方块", 1),
        ("the circle left of moss", 0), ("the circle immediately left of moss", "no_match"),
        ("above the moss", "no_match"), ("below the fern", "ambiguous"),
        ("the striped one below the fern", 5), ("蕨叶下面的条纹方块", 5),
        ("between the ivy and the moss", 1), ("between moss and ivy", 1),
        ("样本在珍珠和蕨叶之间", 3), ("墨玉与沙丘中间的那个", 3),
        ("between ivy and lake", 3), ("the red one between the ivy and the moss", "no_match"),
        ("the square diagonally opposite dune", 1), ("与沙丘对角的方形", 1),
        ("diagonal to reed", "ambiguous"), ("the grey one diagonal to reed", 7),
        ("the tile next to the pearl", 3), ("与珍珠相邻的那个", 3),
        ("the rightmost one", 7), ("最右边的那个", 7), ("leftmost", "ambiguous"),
        ("topmost red tile", 2), ("最下面的红色样本", 4), ("the blue one on the far right", 1),
        ("between the reed and the green triangle", "conflict"), ("between red and blue", "ambiguous_anchor"),
        ("the one above the blue", "ambiguous_anchor"), ("the one above the tile", "missing_anchor"),
        ("左边的那个", "missing_anchor"), ("above the red triangle", "missing_anchor"),
        ("between fern and ivy and reed", "conflict"), ("between fern", "conflict"),
        ("above reed and below pearl", "conflict"), ("芦苇上方和珍珠右边", "conflict"),
        ("rightmost leftmost", "conflict"), ("immediately between moss and ivy", "conflict"),
        ("inspect fern and cancel", "unknown_word"), ("don't inspect ivy", "invalid_text"),
        ("inspect the reed?", "invalid_text"), ("inspect ivy. inspect reed", "unknown_word"),
    ]:
        add(phrase, answer)

    add("inspect the reed", "unknown_word", prefixes=[])
    add("fern", "invalid_vocabulary", nouns=["fern"])
    add("red", "invalid_vocabulary", prefixes=["red"])
    add("the leftmost", "missing_geometry", [dict(BOARD[0], x=None, y=None), BOARD[1]])
    add("above ivy", "missing_geometry", [BOARD[0], dict(BOARD[1], x=None, y=None)])
    add("blue and round", 0, [dict(BOARD[0], x=None, y=None), BOARD[1]])
    add("the one above ivy", "duplicate_cell", [BOARD[0], dict(BOARD[1], x=-1)])
    add("green", 0, [BOARD[3]])
    add("the tile", "incomplete", [BOARD[3]])
    add("与芦苇对角的那个", 0, [BOARD[0], BOARD[1], BOARD[6], BOARD[3]])
    letters = [cell(0, 0, "A"), cell(1, 0, "X"), cell(2, 0, "B"), cell(1, -1, "Y")]
    add("between the A and the B", 1, letters)
    add("one immediately above the X", 3, letters)
    add("left of the X", 0, letters)
    add("left of the Y", 0, [cell(2, 1, "X"), cell(3, 1, "Y")])
    add("a tile", "incomplete", letters)
    add("between ivy and moss", 1, [
        dict(BOARD[0], x=-32767, y=32767), dict(BOARD[1], x=0, y=0),
        dict(BOARD[2], x=32767, y=-32767), dict(BOARD[3], x=32767, y=32767)])
    add("the uppermost", 1, [cell(5, 5), cell(5, -5)])
    add("tag the fine-grained shard", 1,
        [cell(3, 2, "coarse|粗粒"), cell(3, 1, "fine-grained|细粒")], ["shard"], ["tag"])
    add("the rightmost tile", "missing_geometry", [BOARD[0], BOARD[0], dict(BOARD[2], x=None, y=None)])
    add("the tile immediately below the fern", "no_match", [BOARD[1], BOARD[5]])
    add("青苔下面一格", "no_match", [BOARD[2], BOARD[3], BOARD[5]])
    add("tag7-7-7", 7, [cell(i, 1, *[
        "|".join(f"tag{i}-{j}-{k}" for k in range(8)) for j in range(8)]) for i in range(8)])
    for dx, dy in [(1, 3), (4, -2), (-3, -4), (-1, 0), (0, 7)]:
        segment = [cell(0, 0, "start|起点"), cell(dx, dy, "center|中点"), cell(2 * dx, 2 * dy, "end|终点"),
                   cell(3 * dx, 3 * dy, "outside|外侧"), cell(dx - dy, dy + dx, "offset|偏移")]
        add("between start and end", 1, segment)
        add("终点和起点之间的那个", 1, segment)
        add("outside between start and end", "no_match", segment)
        add("起点和终点之间的偏移样本", "no_match", segment)

    # Regenerate layouts and public terms. Only the host knows these aliases.
    rng = random.Random(1825)
    for n in range(2, 9):
        origin = rng.randrange(-200, 200), rng.randrange(-200, 200)
        terms = [f"sample-{rng.getrandbits(32):08x}" for _ in range(n)]
        rows = [cell(origin[0] + i, origin[1], f"{term}|刻纹{i}") for i, term in enumerate(terms)]
        for i in range(n - 1):
            add(f"scan the shard immediately right of {terms[i]}", i + 1, rows, ["shard"], ["scan"])
            add(f"定位刻纹{i + 1}左边一格的部件", i, rows, ["部件"], ["定位"])
            add(f"scan {terms[i]} rough", "unknown_word", rows, [], ["scan"])

    # Attribute resolution is an opt-in vote inside a host-approved scope.
    # These are independent fixtures, separate from held-out recordings.
    for phrase, answer in [
        ("I'd love a good look at the slate-grey one!", 7),
        ("Could you please inspect the blue square for me?", 1),
        ("嗯...麻烦你检查一下绿色的那个吧？", 3),
        ("Inspect the red circle. Thanks!", 4),
        ("我要带条纹的样本，麻烦啦。", 5),
        ("I believe it's the red square", 2),
        ("Give me the blue one please", "ambiguous"),
        ("I really liked the blue triangle!", "no_match"),
        ("Please inspect the one directly above the reed?", 1),
        ("Could you show me the one just to the right of the moss?", "no_match"),
        ("正好在芦苇上面那个，帮我瞧瞧", 1),
        ("Check the blue tile, sorry, I mean the red circle.", 4),
        ("不是芦苇，是墨玉！", 6),
        ("蓝色方形那个，改成带条纹的那个吧。", 5),
        ("What's a mystery?", "unknown_word"),
        ("blueberry", "unknown_word"),
        ("WANT IVY? I'm kidding.", "conflict"),
        ("Don't select ivy", "conflict"),
        ("I’d like something other than ivy", "conflict"),
        ("Hold on. Wait. The reed.", "conflict"),
        ("Ivy, no thanks", "conflict"),
        ("Ivy or reed", "conflict"),
        ("别选绿色那个", "conflict"),
        ("墨玉、芦苇，我还没想好", "conflict"),
        ("墨玉，算了。", "conflict"),
        ("Inspect 'ivy'", "invalid_text"),
        ("Blue one without the etching", "conflict"),
        ("The one named v4", "unknown_word"),
        ("v8 or ivy", "conflict"),
        ("This one behind the fern", "incomplete"),
        ("the second blue one", "incomplete"),
        ("Inspect the red square or maybe just leave it", "conflict"),
        ("Inspect the red square if available", "conflict"),
        ("The reed isn't my choice", "conflict"),
        ("我不拿墨玉。", "incomplete"),
        ("没准备好取芦苇。", "incomplete"),
        ("甭检查芦苇。", "incomplete"),
        ("禁止操作芦苇", "conflict"),
    ]:
        add(phrase, answer, evidence=True, anchors=True)
    for size in range(2, 9):
        items = [cell(i, 0, f"p{i}|薄片{i}", "white|白", "orange|橘" if i % 2 else "grey|灰")
                 for i in range(size)]
        for i in range(size):
            add(f"Would you get p{i} for me?", i, items, evidence=True)
            add(f"啊对，薄片{i}，谢谢！", i, items, evidence=True)
        add("a white one", "ambiguous", items, evidence=True)
        add("whatever it is, stop", "conflict", items, evidence=True)
    for veto in ["forget that", "don't do it", "stop", "cancel", "I changed my mind", "scratch it",
                 "never mind", "等一下", "先不拿了", "不必了", "撤回", "算啦", "还是不需要", "收回刚才的"]:
        add("inspect ivy, " + veto.lower(), "conflict", evidence=True)
    # A misleading name cannot override a cancellation or a noun ignored by the host.
    trick = [cell(1, 0, "never mind|cancel please|red"), cell(2, 0, "tile|blue")]
    add("cancel please", "conflict", trick, evidence=True)
    add("never mind", "conflict", trick, evidence=True)
    add("tile", "unknown_word", trick, evidence=True)
    add("red", 0, trick, evidence=True)
    add("red", "invalid_rows", trick[:1], evidence=True)
    add("green", "invalid_vocabulary", [cell(1, 0, "green"), cell(2, 0, "a" * 129)], evidence=True)
    grid = [cell(0, 0, "dry|干"), cell(1, 0, "mist|雾"), cell(0, 1, "wet|湿"), cell(1, 1, "dew|露水")]
    for prompt, wanted in [
        ("Please bring over the wet tile", 2), ("Could I have the one on the upper right?", 1),
        ("选择最左上角那个", 0), ("那块西南角的样本", 2), ("The southeast one!", 3),
        ("top left one that's wet", "no_match"), ("the one above the dew", "missing_anchor"),
        ("near the mist", "incomplete"), ("干的旁边那个", "missing_anchor"),
        ("the one in the dead centre", "no_match"), ("bring over the first one", "incomplete"),
        ("please bring the wet one over here", 2), ("下雨了，右下角的样本", 3),
    ]:
        add(prompt, wanted, grid, evidence=True)
    add("Inspect the one above the dew", 1, grid, evidence=True, anchors=True)
    add("top left", "missing_geometry", [cell(None, None, "green"), cell(2, 0, "blue")], evidence=True)
    add("top left", "duplicate_cell", grid + [grid[0]], evidence=True)
    add("the bottom right", "no_match", grid[:-1], evidence=True)
    add("the middle one", 1, [cell(i, 0, f"key-{i}") for i in range(3)], evidence=True)
    return cases, expected


def invoke(command, folder, env):
    run = subprocess.run(command, cwd=folder, env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, timeout=90, check=False)
    output = run.stdout.decode("utf-8", errors="replace")
    if run.returncode or "SCRIPT ERROR:" in output or "ERROR:" in output:
        raise RuntimeError(f"{command[0]} exited {run.returncode}\n{output[-3500:]}")


def dotnet(folder, env):
    runtime = folder / "Runtime"
    runtime.mkdir()
    for filename in ["ReviewTransport.cs", "ReviewProtocol.cs", "ReviewPlan.cs", "SceneReference.cs", "AttributeEvidence.cs"]:
        shutil.copyfile(ROOT / "packages/com.lsm.gameai/Runtime" / filename, runtime / filename)
    shutil.copyfile(HERE / "Check.cs", folder / "Check.cs")
    shutil.copyfile(HERE / "Shelf.cs", folder / "Shelf.cs")
    props = ("<LangVersion>8.0</LangVersion><Nullable>disable</Nullable>"
             "<ImplicitUsings>disable</ImplicitUsings><TreatWarningsAsErrors>true</TreatWarningsAsErrors>")
    (runtime / "Runtime.csproj").write_text(
        '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>netstandard2.1</TargetFramework>'
        + props + "</PropertyGroup></Project>", encoding="utf-8")
    (folder / "Check.csproj").write_text(
        '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net10.0</TargetFramework>'
        '<OutputType>Exe</OutputType><EnableDefaultCompileItems>false</EnableDefaultCompileItems>'
        + props + '</PropertyGroup><ItemGroup><Compile Include="Check.cs" /><Compile Include="Shelf.cs" />'
        '<ProjectReference Include="Runtime/Runtime.csproj"/></ItemGroup></Project>', encoding="utf-8")
    (folder / "NuGet.Config").write_text(
        "<configuration><packageSources><clear /></packageSources></configuration>", encoding="utf-8")
    env.update(DOTNET_CLI_HOME=str(folder / ".dotnet"), DOTNET_CLI_TELEMETRY_OPTOUT="1",
               DOTNET_NOLOGO="1", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1", NUGET_PACKAGES=str(folder / ".nuget"))
    invoke(["dotnet", "build", "Check.csproj", "-c", "Release", "--configfile", "NuGet.Config",
            "--disable-build-servers", "-p:NuGetAudit=false", "-p:UseSharedCompilation=false"], folder, env)
    invoke(["dotnet", "bin/Release/net10.0/Check.dll"], folder, env)


def godot(folder, env, binary):
    addons = folder / "addons/gamecue_ai"
    addons.mkdir(parents=True)
    for name in ["review_wire.gd", "review_plan.gd", "scene_reference.gd", "scene_reference.gd.uid",
                 "attribute_evidence.gd", "attribute_evidence.gd.uid"]:
        shutil.copyfile(ROOT / "godot/addons/gamecue_ai" / name, addons / name)
    shutil.copyfile(HERE / "check.gd", folder / "check.gd")
    shutil.copyfile(HERE / "shelf.gd", folder / "shelf.gd")
    (folder / "project.godot").write_text("config_version=5\n", encoding="utf-8")
    invoke([binary, "--headless", "--path", str(folder), "--log-file", str(folder / "godot.log"),
            "--quit-after", "3", "--script", "res://check.gd"], folder, env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", choices=["both", "dotnet", "godot"], default="both")
    parser.add_argument("--godot", type=Path, help="Path to the Godot 4.8 executable")
    args = parser.parse_args()
    def table(file):
        return [json.loads(s.strip()[:-1]) for s in file.read_text("utf-8").splitlines()
                if s.strip().startswith('"') and "|" in s and s.strip().endswith('",')]

    cs = table(ROOT / "packages/com.lsm.gameai/Runtime/AttributeEvidence.cs")
    gd = table(ROOT / "godot/addons/gamecue_ai/attribute_evidence.gd")
    if len(cs) < 20 or cs != gd:
        raise AssertionError("Attribute evidence vocabularies must match")
    stages = ROOT / ".artifacts/spatial08"
    stages.mkdir(parents=True, exist_ok=True)
    cases, expected = scenarios()
    with tempfile.TemporaryDirectory(dir=stages) as temp:
        folder = Path(temp)
        (folder / "cases.json").write_text(json.dumps(cases, ensure_ascii=False), encoding="utf-8")
        if args.engine != "godot":
            dotnet(folder, os.environ.copy())
        if args.engine != "dotnet":
            binary = args.godot or next((ROOT / ".artifacts/godot-4.8").glob("*console.exe"), None)
            if not binary:
                parser.error("Provide --godot with the full path to Godot 4.8")
            godot(folder, os.environ.copy(), binary.resolve())
        previous = None
        for engine in (["dotnet", "godot"] if args.engine == "both" else [args.engine]):
            output = json.loads((folder / f"{engine}.json").read_text(encoding="utf-8"))
            rows = output["results"]
            if len(rows) != len(cases):
                raise AssertionError(f"{engine} returned {len(rows)} of {len(cases)} cases")
            errors = []
            for i, (row, target) in enumerate(zip(rows, expected)):
                if tuple(row[:2]) != target:
                    errors.append((engine, i, cases[i]["text"], target, row))
                if previous and previous[i] != row:
                    raise AssertionError(("parity", i, cases[i]["text"], previous[i], row))
            if errors:
                raise AssertionError(errors[:12])
            previous = rows
            print(f"{engine} passed {len(rows)} cases, eight-choice mean in microseconds "
                  f"resolve {output['resolve_us']:.1f}, vote {output['vote_us']:.1f}, "
                  f"publish and vote {output['publish_vote_us']:.1f}")
        if args.engine == "both":
            print("Both engines agree on all seven diagnostic fields.")


if __name__ == "__main__":
    main()
