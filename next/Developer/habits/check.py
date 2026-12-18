"""Cross-check scores with the selected kit. No external model process or network."""
import argparse
import collections
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
API = runpy.run_path(str(HERE / "teach.py"))
train, scores, dumps, loads = [API[key] for key in ("train", "scores", "dumps", "loads")]
EXAMPLE = HERE / "examples"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data.encode("utf-8")).hexdigest()


def rejected(callback, name):
    try:
        callback()
    except ValueError:
        return
    raise ValueError("Accepted " + name)


class Suite:
    def __init__(self):
        self.profiles, self.inputs, self.expected = {}, [], []
        self.report = {"python_rejections": [], "cases": {}}

    def case(self, label, text, cue, valid=True, expected=None):
        index = self.profiles.setdefault(text, len(self.profiles))
        if valid:
            proposal = scores(loads(text), cue)
        else:
            proposal = {}
        gesture, strength = next(iter(proposal.items()), ("still", 0))
        if expected is not None:
            check(gesture == expected, label + " produced " + gesture)
        row = (str(index), ",".join(cue["choices"]), cue["plot"], cue["beat"], cue["tone"],
               ",".join(cue.get("traits", [])), ",".join(cue.get("played", [])),
               cue.get("role", ""), ",".join(cue.get("words", [])))
        self.inputs.append("\t".join(row))
        self.expected.append(f"H|{int(valid)}|{gesture}|{strength}")
        if label:
            self.report["cases"][label] = [int(valid), gesture, strength]
        return gesture, strength

    def checks(self):
        cues, labels = [API["rows"](EXAMPLE / name) for name in ("cues.json", "preferences.json")]
        raw = dumps(train(cues, labels))
        check(raw == dumps(train(cues[::-1], labels)), "Ordering changed training")
        changed = [dict(c, id="x" + str(i), scene="other") for i, c in enumerate(cues)]
        check(raw == dumps(train(changed, [dict(k, id=c["id"], reason="unused")
                                           for c, k in zip(changed, labels)])), "ID or scene leakage")
        for c, label in zip(cues, labels):
            self.case("demo_" + c["id"], raw, c, expected=label["intent"])
        a, b = cues[0], cues[3]
        first, second = a["choices"]
        self.case("crlf", raw.replace("\n", "\r\n"), b, expected=second)
        self.case("new_role", raw, dict(b, role="newcomer", plot="changed"), expected=second)
        self.case("role_a", raw, dict(a, plot="new", traits=[]), expected=first)
        self.case("role_b", raw, dict(a, plot="new", traits=[], role="pilot"), expected=second)
        self.case("word_prefix", raw, dict(a, beat="offering", tone="new", plot="new"), expected=first)
        self.case("word_field", raw, dict(a, beat="new", tone="new", words=["wayfinding"]), expected=first)
        self.case("known_word_only", raw, dict(b, beat="void", tone="cold"), expected=second)
        self.case("unknown", raw, dict(b, beat="void", tone="cold", words=[]), expected="still")
        self.case("recent_once", raw, dict(b, played=[second]), expected=second)
        repeated = dict(b, played=[second] * 2)
        self.case("recent_blocked", raw, repeated, expected="still")
        self.case("repeat_off", dumps(train(cues, labels, repeat=0)), repeated, expected=second)
        self.case("higher_margin", dumps(train(cues, labels, margin=1000)), b, expected="still")
        short = self.case("ring4", raw, dict(b, played=[first] * 4), expected=second)
        check(short == self.case("ring64", raw, dict(b, played=[second] * 60 + [first] * 4)), "Rollover")
        self.case("witnessed_still", raw, dict(b, played=[second, second, "none"]), expected=second)
        tied = train([a, dict(a, id="copy")], [labels[0], {"id": "copy", "intent": second}])
        self.case("tie", dumps(tied), a, expected="still")
        catalog = ["camera-2", "Y", "Etude.v3", "blink", "B", "f", "Step", "action_8"]
        many = dict(b, choices=catalog)
        self.case("eight_ids", dumps(train([many], [{"id": b["id"], "intent": "B"}])),
                  dict(many, choices=catalog[::-1]), expected="B")
        for label, edit in {
            "unknown_receipt": dict(played=["absent"]), "excess_history": dict(played=[first] * 65),
            "unknown_old_receipt": dict(played=["absent"] + [first] * 4),
            "invalid_beat": dict(beat="bad beat"), "excess_trait": dict(traits=["a" * 33]),
            "duplicate_traits": dict(traits=["a", "a"]), "excess_words": dict(words=list("abcdefghi")),
        }.items():
            self.case(label, raw, dict(a, **edit), expected="still")
        for ids in ([first, first], ["absent", first], ["none"], ["still"], [], catalog + ["i"]):
            self.case("bad_catalog_" + str(len(self.inputs)), raw, dict(a, choices=ids), False)
        lines = raw.splitlines()[:-1]

        def signed(rows):
            body = "\n".join(rows) + "\n"
            return body + digest(body) + "\n"

        bad = {
            "checksum": raw[:-4] + "zzz\n", "oversize": "x" * 131073, "truncated": raw[:-1],
            "duplicate_feature": signed(lines + [lines[-1]]), "bad_order": signed(lines[:1] + lines[:0:-1]),
            "unknown_feature": signed([lines[0], "u:move|1|2|3"]),
            "bad_weight": signed([lines[0], "w:move|1|2|1001"]),
            "unsafe_key": signed([lines[0], "l:foreign|1|2|3"]),
            "bad_columns": signed([lines[0], "w:move|1|2"]),
            "non_integer": signed([lines[0], "w:move|0.5|2|3"]),
            "negative_zero": signed([lines[0], "w:move|-0|2|3"]),
            "invalid_repeat": signed([lines[0].replace("|2|", "|5|"), *lines[1:]]),
            "invalid_margin": signed([lines[0].replace("|100|", "|0|"), *lines[1:]]),
            "bad_version": signed([lines[0].replace("GCH1", "GCH0"), *lines[1:]]),
            "feature_limit": signed([lines[0]] + [f"w:x{i:04}|0|0|0" for i in range(2049)]),
        }
        for label, text in bad.items():
            rejected(lambda: loads(text), label)
            self.case(label, text, b, False)
        for label, callback in {
            "unpaired": lambda: train(cues, labels[:-1]),
            "duplicate_cue_id": lambda: train(cues + cues[:1], labels),
            "duplicate_label_id": lambda: train(cues, labels + labels[:1]),
            "unknown_label": lambda: train(cues, [dict(labels[0], intent="foreign")] + labels[1:]),
            "label_in_input": lambda: train([dict(a, intent=first)] + cues[1:], labels),
            "unknown_label_key": lambda: train(cues, [dict(labels[0], weight=50)] + labels[1:]),
            "boolean_repeat": lambda: train(cues, labels, True),
            "float_margin": lambda: train(cues, labels, margin=1.5),
            "duplicate_json": lambda: json.loads('{"id":"x","id":"y"}', object_pairs_hook=API["unique_object"]),
        }.items():
            rejected(callback, label)
            self.report["python_rejections"].append(label)

    def study(self, folder):
        cues = API["rows"](folder / "open/cues.json")
        labels = API["rows"](folder / "sealed/preferences.json")
        published = dumps(train(cues, labels))
        check(published == (HERE / "example.gch").read_text("ascii"), "Published profile differs")
        check(len(cues) == 60 and len({r["scene"] for r in cues}) == 5, "Wrong public collection")
        for cue in cues:
            self.case(None, published, cue)
        results = {"profile_bytes": len(published), "profile_sha256": digest(published), "folds": []}
        self.report["development"] = results
        counts = collections.Counter()
        for scene in sorted({r["scene"] for r in cues}):
            fit = [r for r in cues if r["scene"] != scene]
            train_ids = {r["id"] for r in fit}
            model = dumps(train(fit, [k for k in labels if k["id"] in train_ids]))
            rows = []
            for cue in cues:
                if cue["scene"] != scene:
                    continue
                check(cue["id"] not in train_ids, "Leakage")
                pred, score = self.case(None, model, cue)
                rev = self.case(None, model, dict(cue, choices=cue["choices"][::-1]))
                check(rev == (pred, score), "Order-sensitive scores")
                target = next(k["intent"] for k in labels if k["id"] == cue["id"])
                counts["match" if pred == target else "unwanted" if target == "still"
                       else "missed" if pred == "still" else "other"] += 1
                rows.append([cue["id"], target, pred, score])
            check(len(rows) == 12 and len(fit) == 48, "Scene split")
            results["folds"].append({"held_scene": scene, "train_count": len(fit),
                                     "train_profile_sha256": digest(model), "rows": rows})
        results["totals"] = {key: counts[key] for key in ("match", "unwanted", "missed", "other")}


def verify(suite, work, args, host, tool):
    gd = host == "godot"
    folder = work if gd else work / "Runtime"
    folder.mkdir(exist_ok=True)
    src = args.kit / ("Godot/addons/gamecue_reader" if gd else "CSharp/Runtime")
    sources = ["StoryAdvisor"]
    if args.direction:
        sources += ["GestureRecollection", "StoryWorker", "GesturePlayer", "GestureWeights",
                    "LocalStoryWire", "GestureDirection"]
    for stem in (*sources, "GestureHabits"):
        name = (re.sub(r"(?<!^)([A-Z])", r"_\1", stem).lower() + ".gd" if gd else stem + ".cs")
        root = (HERE / "runtime" if stem == "GestureHabits" else args.direction / "runtime"
                if stem == "GestureDirection" else src)
        shutil.copyfile(root / name, folder / name)
    for name in (["probe.gd", "integration.gd"] if gd else ["Probe.cs", "Integration.cs"])[:2 if args.direction else 1]:
        shutil.copyfile(HERE / "checks" / (name + ".inc"), work / name)
    for profile, index in suite.profiles.items():
        (work / f"{index}.gch").write_bytes(profile.encode("ascii"))
    (work / "rows.tsv").write_bytes(("\n".join(suite.inputs) + "\n").encode("ascii"))
    env = dict(os.environ, **{key: str(work) for key in (
        "TEMP", "TMP", "TMPDIR", "APPDATA", "LOCALAPPDATA", "HOME", "USERPROFILE", "DOTNET_CLI_HOME",
        "NUGET_PACKAGES")}, DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_CLI_UI_LANGUAGE="en",
        DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false")

    def run(*command):
        proc = subprocess.run(command, cwd=work, env=env, stdin=subprocess.DEVNULL, timeout=100,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        text = proc.stdout.decode("utf-8-sig", "replace")
        if proc.returncode or "ERROR:" in text or "leaked at exit" in text:
            raise RuntimeError(host + "\n" + text[-1800:])
        return text

    if gd:
        (work / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Habits"\n', "ascii")
        log = run(tool, "--headless", "--path", work, "--log-file", work / "test.log",
                  "--quit-after", "3", "--script", "res://probe.gd")
        version = next(row.split()[2] for row in log.splitlines() if row.startswith("Godot Engine "))
    elif host == "unity_mono":
        data = (tool if tool.is_dir() else tool.parent) / "Data"
        net = data / "NetStandard"
        csc = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
               "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+", "-optimize+",
               "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
        csc += ["-r:" + str(p) for p in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll"))]
        if args.direction:
            csc.append("-define:DIRECTION")
        run(*csc, "-target:library", "-out:Habits.dll", *sorted(folder.glob("*.cs")))
        run(*csc, "-target:exe", "-out:Checks.exe", "-r:Habits.dll", *sorted(work.glob("*.cs")))
        mono = data / "MonoBleedingEdge/bin/mono.exe"
        version = re.search(r"Mono JIT compiler version ([\d.]+)", run(mono, "--version"))[1]
        log = run(mono, "Checks.exe")
    else:
        config = ('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><LangVersion>8.0</LangVersion>'
                  '<TargetFramework>{}</TargetFramework><Nullable>disable</Nullable>'
                  '<TreatWarningsAsErrors>true</TreatWarningsAsErrors><ImplicitUsings>disable</ImplicitUsings>'
                  '</PropertyGroup>{}</Project>')
        (work / "NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>")
        (folder / "Habits.csproj").write_text(config.format("netstandard2.1", ""))
        (work / "Checks.csproj").write_text(config.format("net10.0",
            '<PropertyGroup><OutputType>Exe</OutputType></PropertyGroup><ItemGroup>'
            '<Compile Remove="Runtime/**/*.cs"/><ProjectReference Include="Runtime/Habits.csproj"/></ItemGroup>'))
        options = ["-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false",
                   "-p:UseSharedCompilation=false", "-p:NuGetAudit=false"]
        if args.direction:
            options.append("-p:DefineConstants=DIRECTION")
        version = run(tool, "--version").strip()
        run(tool, "restore", "Checks.csproj", "--configfile", "NuGet.Config", *options)
        run(tool, "build", "Checks.csproj", "--no-restore", "-c", "Release", *options)
        log = run(tool, "bin/Release/net10.0/Checks.dll")
    output = [r for r in log.splitlines() if r.startswith("H|")]
    check(len(output) == len(suite.expected), host + " missing outputs")
    for i, (actual, expected) in enumerate(zip(output, suite.expected)):
        check(actual == expected, f"{host} row {i}: {actual} != {expected}")
    check(log.splitlines().count("DIRECTION_OK") == int(bool(args.direction)), "Missing integration")
    return {"version": version, "rows": len(output), "sha256": digest("\n".join(output) + "\n"),
            "direction_skip_veto_accept": bool(args.direction)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--kit", required=True, type=Path, help="DevKit containing CSharp and Godot")
    cli.add_argument("--direction", type=Path, help="Optional direction module directory for live provider checks")
    cli.add_argument("--study", type=Path, help="Public transfer directory for leave-one-scene-out checks")
    cli.add_argument("--engine", type=Path, required=True, help="Godot 4.8 console")
    cli.add_argument("--editor", type=Path, required=True, help="Unity 2022.3 Editor directory")
    cli.add_argument("--scratch", type=Path)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    suite = Suite()
    suite.checks()
    if args.study:
        suite.study(args.study)
    suite.report["hosts"] = {}
    for host, tool in (("godot", args.engine.resolve()), ("dotnet", "dotnet"), ("unity_mono", args.editor.resolve())):
        with TemporaryDirectory(dir=args.scratch) as temp:
            suite.report["hosts"][host] = verify(suite, Path(temp).resolve(), args, host, tool)
    print(json.dumps(suite.report["hosts"], indent=2))
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(suite.report, stream, indent=2, sort_keys=True)
            stream.write("\n")


if __name__ == "__main__":
    main()
