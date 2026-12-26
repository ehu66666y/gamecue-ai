"""Install a clean Windows kit, prepare four roles and run the actual Godot CPU overlay."""
from __future__ import annotations
import argparse
import base64
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build
import export
from real_models import DEV as DEVELOPMENT
from worker_pins import NEW

STORY = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
ENCODER = DEVELOPMENT["bge-small-zh-v1.5-f16.gguf"]
ROLES = ["encoder", "motion", "reader", "story"]
GODOT = "Godot_v4.8-stable_win64.exe"


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(p):
    with p.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def record(p, obj):
    with p.open("xb") as stream:
        stream.write((json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True, indent=2) + "\n")
                     .encode("utf8"))


def install(args, scratch):
    base = build.assemble(args.developer / build.GD / "speech.bin")
    build.verify(base, args.developer)
    expected = export.kit(base, export.tools(base, args.tool_source, args.workers))
    archive = args.archive.read_bytes()
    check(args.archive.name == export.WINDOWS, "Not the complete Windows developer kit")
    # Compare inventory and every uncompressed byte to independently assembled files before any execution.
    export.engine_export().verify_archive(export.WINDOWS, archive, expected)
    import zipfile
    from io import BytesIO
    root = scratch / "海边 游戏"
    with zipfile.ZipFile(BytesIO(archive)) as source:
        build.write({name: source.read(name) for name in expected}, root)
    build.verify(expected, root)
    return root / "Developer"


def prepare(d, encoder, story, out):
    models = d / "Models"
    state = d / "Builds"
    active = state / "active.json"
    for src, pin, name in ((encoder, ENCODER, "寻路输入.dat"), (story, STORY, "故事.gguf")):
        check(src.resolve(strict=True) == src.absolute() and digest(src) == pin, "Unexpected model data")
        shutil.copyfile(src, models / name)
        check(digest(models / name) == pin, "Copy mismatch")
    reader = d / "DevKit/CSharp/Resources/GameCueLab.bytes"
    shutil.copyfile(reader, models / "指令头")
    motion = (d / "DevKit/CSharp/Runtime/GestureWeights.cs").read_text("utf-8")
    weights = re.findall(r'"([A-Za-z0-9+/=]+)"', motion)
    (models / "手势样本.bin").write_bytes(base64.b64decode("".join(weights), validate=True))
    def call(name, mode=None, *, reject=False):
        cmd = [sys.executable, "-I", "-B", "-S", "-X", "utf8", str(d / "swap.py"), "--json"]
        if mode:
            cmd.append(mode)
        start = perf_counter_ns()
        child = subprocess.run(cmd, stdin=subprocess.DEVNULL, cwd=d, capture_output=True, timeout=480)
        wall = round((perf_counter_ns() - start) / 1e6, 3)
        check(child.returncode == (1 if reject else 0), f"Unexpected result in {name}: {child.stdout[-350:]!r}")
        result = json.loads(child.stdout)
        check(result["network"] is False and not result["qualifiedForRelease"], "Unexpected network or release claim")
        check(str(d) not in str(result), "Private path in report")
        record(out / (name + ".json"), result)
        print(name, result["status"], wall, "ms", flush=True)
        return result

    def decisions(result):
        return {kind: [row["decision"] for row in rows] for kind, rows in result["decisions"].items()}

    plan = call("01-plan")
    check(not state.exists() and plan["readOnly"] and sorted(plan["decisions"]) == ROLES, "Cold plan changed files")
    first = call("02-apply", "--apply")
    check(first["activeChanged"] and first["exampleRecipe"] and not first["fullTraining"], "Expected sample fit")
    check(decisions(first) == {"encoder": ["built"], "motion": ["checked"], "reader": ["checked"],
                               "story": ["reuse_worker"]}, "A role was not prepared")
    details = first["decisions"]
    check(details["reader"][0]["checks"]["episodes"] == 420 and
          details["motion"][0]["checks"]["changedSamples"] == 0 and
          details["story"][0]["probe"]["cancelAcknowledged"] and
          details["encoder"][0]["conversion"]["target"] == "Q8_0", "Missing runtime evidence")
    expected = first["digest"]
    current = digest(active)
    def unchanged(result):
        check(digest(active) == current and not result["activeChanged"], "Active pointer changed")
    verified = call("03-verify", "--verify")
    unchanged(verified)
    check(verified["verified"] == ROLES and verified["digest"] == expected, "Missing verified role")
    (models / "指令头").rename(models / "重命名.gcue")
    shutil.copyfile(models / "重命名.gcue", models / "相同内容")
    reuse = call("04-reuse")
    unchanged(reuse)
    check(reuse["duplicates"] == 1 and decisions(reuse) == {k: ["reuse"] for k in ROLES},
          "The same bytes should remain reusable")
    # Simulate the interrupted copy of an additional file. Never change the originals.
    (models / "未复制完.gguf").write_bytes(b"GGUF")
    failed = call("05-refuse", "--apply", reject=True)
    unchanged(failed)
    check(failed["status"] == "blocked", "An incomplete input must not become active")
    refresh = call("06-refresh", "--refresh")
    unchanged(refresh)
    check(refresh["retained"] == ROLES and refresh["digest"] == expected, "Refresh read an untrusted new inbox")
    last = call("07-verify", "--verify")
    unchanged(last)
    check(last["digest"] == expected and last["verified"] == ROLES, "Prior build no longer usable")
    folder = state / json.loads(active.read_bytes())["ready"]["root"]
    check(folder.resolve(strict=True).is_relative_to(state.resolve(strict=True)), "Invalid ready folder")
    header = json.loads((folder / "overlay.json").read_bytes())
    check(header["configuration"] == expected and header["roles"] == ROLES and not header["launchAutomatically"],
          "Unexpected overlay settings")
    check(digest(folder / "GameCueStory/StoryWorker.exe") == NEW["worker"] and
          digest(folder / "GameCueStory/manifest.json") == NEW["manifest"] and
          digest(folder / "CSharp/Resources/GameCueLab.bytes") ==
          digest(folder / "Godot/addons/gamecue_reader/speech.bin") == digest(reader),
          "Delivered worker or engine resource mismatch")
    return folder, details["encoder"][0]["validation"]


def playback(dev, overlay, root):
    project = root / "接入 演练"
    shutil.copytree(overlay / "Godot", project)
    (project / "playback.gd").write_bytes((HERE / "playback.gd").read_bytes())
    data = dev / "autofit/example"
    for name in ("desk.json", "desk.en.json", "validation.json"):
        shutil.copyfile(data / name, project / name)
    answers = json.loads((data / "validation.json").read_bytes())
    (project / ".godot").mkdir()
    (project / ".godot/extension_list.cfg").write_text(
        "res://addons/gamecue_ai/native/gamecue.gdextension\n", encoding="utf-8")
    (project / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="GameCueOfflineInstall"\n'
        '[threading]\nworker_pool/max_threads=2\n', encoding="utf8")
    editor = root / "工具"
    editor.mkdir()
    shutil.copyfile(dev / "Tools/engine" / GODOT, editor / GODOT)
    (editor / "_sc_").touch()
    private = root / "玩家资料"
    private.mkdir()
    env = {k: str(private) for k in ("APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "USERPROFILE")}
    system = os.environ["SystemRoot"]
    env.update(SystemRoot=system, WINDIR=system, PATH=str(Path(system) / "System32"))
    passes = []
    for source in ("extracted", "cached"):
        output = root / (source + ".log")
        run = subprocess.run([editor / GODOT, "--headless", "--path", project, "--max-fps", "0",
                              "--log-file", output, "--script", "res://playback.gd"],
                             env=env, cwd=project, stdin=subprocess.DEVNULL, capture_output=True, timeout=75,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        text = output.read_text("utf-8", errors="replace") if output.exists() else ""
        check(run.returncode == 0 and "ERROR:" not in text and "leaked at exit" not in text,
              f"Playback returned {run.returncode}, see private log {output.name}\n{text[-1200:]}")
        begin, = [json.loads(s[7:]) for s in text.splitlines() if s.startswith("GCLOAD ")]
        check(begin["status"]["files"] == {"intent": source, "profile": "ready"}, "Unexpected model load")
        rows = [json.loads(s[7:]) for s in text.splitlines() if s.startswith("GCSTEP ")]
        check(len(rows) == len(answers) == 12 and [r["id"] for r in rows] == [a["id"] for a in answers],
              "Incomplete native replay")
        mismatch = [i for i, (row, answer) in enumerate(zip(rows, answers, strict=True))
                    if row["route"] != answer["expected"]]
        active = [i for i in mismatch if rows[i]["route"] != "unknown"]
        passes.append({"load": begin, "rows": rows, "wrong": mismatch, "wrongActive": active})
    check([r["route"] for r in passes[0]["rows"]] == [r["route"] for r in passes[1]["rows"]],
          "Cached answers differ from fresh startup")
    return passes


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "developer", "workers", "tool-source", "encoder", "story", "scratch", "out"):
        p.add_argument("--" + name, type=Path, required=True)
    a = p.parse_args()
    if sys.platform != "win32":
        p.error("Use Windows x64 with .NET 10")
    a.out.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory(dir=a.scratch.resolve(strict=True), prefix="mixed-") as scratch:
        root = Path(scratch)
        dev = install(a, root)
        overlay, validation = prepare(dev, a.encoder, a.story, a.out)
        passes = playback(dev, overlay, root)
        record(a.out / "08-game.json", {"archiveSHA256": digest(a.archive), "passes": passes})
        for repeat in passes:
            check(len(repeat["wrong"]) == validation["wrong"] and not repeat["wrongActive"],
                  "Runtime did not match validation or returned a wrong active reply")
            print(repeat["load"]["status"]["files"]["intent"], len(repeat["rows"]), "queries,",
                  len(repeat["wrong"]), "missed,", len(repeat["wrongActive"]), "wrong active")


if __name__ == "__main__":
    main()
