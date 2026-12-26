"""Compare class-tag previews and settlement in isolated copies of an assembled DevKit."""
from argparse import ArgumentParser
from itertools import permutations
from pathlib import Path
import os
import shutil
import subprocess

HERE = Path(__file__).resolve().parent


def cases():
    # id, label, localized alias, tags, verbs, horizontal, distance, player distance, alignment.
    # The unrelated vase would win every unconstrained left/near/aim comparison.
    a = ["a", "Mint", "薄荷", "herb,flora", "inspect,move", -2, 5, 2, .91]
    b = ["b", "Lily", "百合", "flora", "inspect,move", 1, 2, 6, .98]
    x = ["x", "Vase", "瓷瓶", "decor", "inspect,move", -5, .5, .4, .999]
    room, rows = [a, b, x], []

    def change(item, index, value):
        return [i[:index] + [value] + i[index+1:] if i == item else i for i in room]

    def add(text, want="", items=room, offer="", book="tag", reason=""):
        fields = [book, offer, text, *(";".join(map(str, i)) for i in items)]
        expected = reason or ("spatial_tag" if want and book == "tag" else "")
        rows.append(("\t".join(fields), want, expected))

    left = "Inspect the leftmost plant."
    zh = "帮我检查最左边的植物。"
    near = "Inspect the nearest plant."
    pair = "Of the two plants, inspect the one closer to me."
    side = "Inspect the plant on the left."
    gaze = "Inspect the plant I'm pointing at."
    for order in permutations(room):
        for text, target in [(left, "a"), (zh, "a"), (near, "b"), (pair, "a"),
                             (side, "a"), (gaze, "b"), ("检查右边的绿植。", "b")]:
            add(text, target, order)
    add("Inspect the rightmost POTTED\u00a0  PLANT.", "b")
    add("Inspect the nearest of the two potted plants.", "b")
    add("Of the two potted plants, inspect the one closest to you.", "b")
    add("Could you inspect the leftmost plant?", "a")
    add("检查离我最近的那株植物。", "a")
    add("这两株植物中，检查左边那株。", "a")
    add("帮我检查两盆植物里最右边的那一盆。", "b")
    add("那两株植物里，检查离我最近的那株。", "a")
    add("这两株植物中，检查左边那株。", items=[a, x])
    add("这两株植物中，检查左边那株。", items=change(x, 3, "flora"))
    add("这两株植物中，检查左边那盆。")
    add("这两株植物中，别检查左边那株。")
    add("检查离我最近的植物。", "a")
    add("检查最远的植物。", "a")
    for text in ("Inspect the plant nearest to us.", "检查离我们最近的植物。"):
        add(text)
        add(text, "b", change(a, 7, 9))
        add(text, items=change(a, 7, ""))
        add(text, items=change(a, 7, 6.0004))
    add("Inspect the plant farthest from us.", "a", change(a, 7, 10))
    add("Inspect the plant farthest from us.", items=change(a, 7, ""))
    add("The plant on my right.", "b", offer="inspect")
    add("Inspect the plant on the far left.", "a")
    add(side, "a", [a, x])
    add(gaze, "b", [b, x])
    add(zh, "a", change(x, 5, ""))
    add(left, "a", change(x, 4, "move"))
    add(left, "a", change(x, 1, "Paper plant"))
    for text in (left, zh, near, pair):
        add(text, items=[a, x])
        add(text, items=[x])
    add(side, items=[b, x])
    add(side, items=change(b, 5, -1))
    add(gaze, items=change(a, 8, .9799))
    add(gaze, items=[[*b[:8], .89], x])
    add(left, items=change(a, 3, "Flora"))
    add(left, items=change(a, 3, ""))
    add(left, items=[[*i[:3], "", *i[4:]] for i in room])
    add(left, items=change(a, 5, 1.0004))
    add(left, items=change(b, 5, ""))
    add(left, items=change(a, 4, "move"))
    add(near, items=change(b, 4, "move"))
    add(pair, items=change(a, 4, "move"))
    add(pair, items=change(x, 3, "flora"))
    add(pair, items=change(b, 7, ""))
    add(near, items=change(a, 6, 2.0004))
    add(left, items=change(x, 1, "Mint"))
    add(left, items=change(x, 2, "plant"))
    add(left, offer="move")
    # A pure live reader historically proposes the room's leftmost item.
    # In this mode the new map must never influence the proposal.
    add(left, "x", book="live", reason="left")
    add(zh, "x", book="live", reason="left")
    add("Inspect the plant.", book="live")
    add(left, book="empty")
    add(zh, book="old")
    add("Inspect Mint.", "a", book="live")
    add("Inspect Mint.", "a", book="old")
    add("Inspect Mint.", "a", book="empty")
    add("检查百合。", "b", reason="request_scope")
    add(near, "x", change(x, 3, "flora"))
    for text in ("Inspect the plant.", "Inspect flora.", "Inspect the leftmost flower.",
                 "Inspect the three plants on the left.", "Inspect the two plants on the left.",
                 "Inspect the leftmost two plants.", "Inspect all the plants on the left.",
                 "检查左边的两盆植物。", "检查最左边的植物，不，最右边的。",
                 "Inspect the leftmost plant or the rightmost plant.", "Inspect the leftmost plant?",
                 "Inspect the plant to the left of Vase.", "Inspect the leftmost plant, no, the right.",
                 "Don't inspect the leftmost plant.", "If I say inspect the leftmost plant, wait.",
                 "She said 'inspect the leftmost plant'.", "Inspect the leftmost plant, then cancel.",
                 "别检查最左边的植物。", "我说的是“检查最左边的植物”。", "检查最左边的植物，算了。",
                 "检查最左边的植物，等我确认。", "Inspect the leftmost \ue003plant."):
        add(text)
    return rows


def run(cwd, args, log):
    scratch = cwd.parent / "scratch"
    scratch.mkdir(exist_ok=True)
    env = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_CLI_HOME=str(scratch),
               DOTNET_NOLOGO="1", DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1",
               NUGET_PACKAGES=str(scratch / "nuget"), TEMP=str(scratch), TMP=str(scratch), APPDATA=str(scratch))
    child = subprocess.run(args, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
    out = child.stdout.decode("utf8", "replace").lstrip("\ufeff").replace("\r\n", "\n")
    (cwd.parent / (log + ".log")).write_text(out, encoding="utf8")
    if child.returncode or "ERROR:" in out:
        raise RuntimeError(f"{log} failed\n{out[-2000:]}")
    return out


def managed(cs, kit, editor):
    shutil.copytree(kit / "CSharp/Runtime", cs / "Runtime")
    shutil.copyfile(kit / "CSharp/Resources/GameCueLab.bytes", cs / "speech.bin")
    shutil.copyfile(HERE / "classes.cs.inc", cs / "Classes.cs")
    shutil.copyfile(kit / "probes/NuGet.Config", cs / "NuGet.Config")
    (cs / "Directory.Build.props").write_text("""<Project><PropertyGroup>
  <LangVersion>8.0</LangVersion><Nullable>disable</Nullable><ImplicitUsings>disable</ImplicitUsings>
  <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
</PropertyGroup></Project>""", encoding="utf8")
    (cs / "Runtime/Library.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup><TargetFramework>netstandard2.1</TargetFramework></PropertyGroup>
</Project>""", encoding="utf8")
    (cs / "Classes.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup><TargetFramework>net10.0</TargetFramework><OutputType>Exe</OutputType></PropertyGroup>
  <ItemGroup><Compile Remove="Runtime/**/*.cs"/><ProjectReference Include="Runtime/Library.csproj"/></ItemGroup>
</Project>""", encoding="utf8")
    run(cs, ["dotnet", "restore", "Classes.csproj", "--configfile", "NuGet.Config"], "restore")
    run(cs, ["dotnet", "build", "Classes.csproj", "--no-restore", "--disable-build-servers", "-c", "Release"], "build")
    yield "dotnet", run(cs, ["dotnet", "bin/Release/net10.0/Classes.dll"], "dotnet")
    if editor:
        data = editor.resolve(strict=True).parent / "Data"
        net = data / "NetStandard"
        compiler = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll", "-nologo",
                    "-noconfig", "-nostdlib", "-langversion:8.0", "-define:UNITY_2022_3_OR_NEWER;UNITY_STANDALONE_WIN",
                    "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
        compiler.extend("-r:" + str(p) for p in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll")))
        sources = sorted(p.relative_to(cs) for p in (cs / "Runtime").glob("*.cs"))
        run(cs, [*compiler, "-target:library", "-out:Runtime.dll", *sources], "mono-runtime")
        run(cs, [*compiler, "-target:exe", "-r:Runtime.dll", "-out:Classes.exe", "Classes.cs"], "mono-driver")
        yield "mono", run(cs, [data / "MonoBleedingEdge/bin/mono.exe", "Classes.exe"], "mono")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--kit", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--editor", type=Path)
    args = parser.parse_args()
    root, kit = args.out.resolve(), args.kit.resolve(strict=True)
    if root.is_relative_to(kit):
        raise ValueError("Keep test files outside the kit")
    root.mkdir(parents=True)
    rows = cases()
    cs, gd = root / "CSharp", root / "Godot"
    cs.mkdir()
    (cs / "cases.tsv").write_text("\n".join(row[0] for row in rows), encoding="utf8")
    results = dict(managed(cs, kit, args.editor))
    if args.engine:
        shutil.copytree(kit / "Godot/addons", gd / "addons")
        (gd / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Classes"\n', encoding="utf8")
        shutil.copyfile(HERE / "classes.gd.inc", gd / "classes.gd")
        shutil.copyfile(cs / "cases.tsv", gd / "cases.tsv")
        results["godot"] = run(gd, [args.engine.resolve(strict=True), "--headless", "--path", gd,
                                    "--log-file", gd / "test.log", "--script", "res://classes.gd"], "godot")
    reference, failed = None, False
    for name, out in results.items():
        trace = [s[4:].split("|") for s in out.splitlines() if s.startswith("OBS ")]
        if "CLASSES PASS" not in out or len(trace) != len(rows):
            raise SystemExit(f"{name} incomplete\n{out[-1200:]}")
        errors = []
        for i, ((line, want, reason), got) in enumerate(zip(rows, trace, strict=True)):
            book, _, text, *_ = line.split("\t")
            correct = got[:3] == ["preview", "inspect", want] if want else got[0] != "preview"
            if (not correct or len(got) != 4 or got[3] in ("timeout", "stale") or
                    (reason and reason != got[3]) or (reference is not None and reference[i] != got)):
                errors.append((i, book, text, want, reason, got, reference[i] if reference else ""))
        reference = trace if reference is None else reference
        print(name, len(trace), "cases", len(errors), "errors", flush=True)
        for error in errors[:20]:
            print(*error)
        failed |= bool(errors)
    if failed:
        raise SystemExit("Class mapping regression")


if __name__ == "__main__":
    main()
