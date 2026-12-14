"""Package and smoke-test the two local GameCue Windows releases. Python 3.11+."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.8.0"
OUT = ROOT / "dist" / VERSION
TRAINING = ROOT / "benchmarks/results/2026-12-13-specialists/training.json"
ADDON = "addons/gamecue_ai/"
FIRST_SCENE = ADDON + "examples/first_scene/"
FIRST_FILES = ("first_scene.tscn", "first_scene.gd", "ferry_art.gd")
COMMAND_GUIDES = ("docs/COMMANDS.md", "docs/COMMANDS.zh-CN.md")
NATIVE = ADDON + "native/"
DLLS = {"gamecue.dll", "llama.dll", "ggml.dll", "ggml-base.dll", "libomp.dll", "msvcp140.dll",
        "vcruntime140.dll", "vcruntime140_1.dll", "ggml-cpu-x64.dll"}
BACKENDS = {"ggml-cpu-" + arch + ".dll" for arch in (
    "alderlake", "cannonlake", "cascadelake", "cooperlake", "haswell", "icelake", "ivybridge",
    "piledriver", "sandybridge", "sapphirerapids", "skylakex", "sse42", "zen4")}
NOTICES = {"LICENSE", "NOTICE", "AUTHORS.md", "Godot-LICENSE.txt", "Godot-COPYRIGHT.txt",
           "ggml-LICENSE.txt", "llama.cpp-LICENSE.txt", "OpenMP.txt", "THIRD-PARTY.md",
           "model-manifest.json", "Models/BGE-LICENSE.txt", "Models/Models.txt", "Models/sources.json"}
PLAY = "Play - 开始游戏.txt"
CUEPACK_FILES = ("rain.cuepack", "cabin.json", "ferry.json", "example-encoder.json",
                 "source/manifest.json", "source/vocabulary.json", "source/reactions.json",
                 "source/checks.json", "source/clips.json", "source/head.json")
MARKET_GUIDE = """这些小场景只用于教学。实际项目需用自己的地图、用语、权限和设备重新测量。
从小屋点「去雨亭」。按 W 掀帘，P 预览，C 确认，Esc 取消。这里用视线和规则判断，不调用模型。
在左上角打开「雨夜小屋」菜单，可回忆刚发生的事、按 F6 保存小屋或按 F9 读档。
选择「百人避雨」，按空格让雨落下。左键敲铃，右键让一人停下，Tab 切换事件分发方式，Home 回屋。

These small scenes are teaching examples. Test your own maps, language, permissions and devices.
From the house, choose Rain Shelter. Press W to lift the blind, P to preview, C to confirm and
Esc to cancel. This exercise relies on sight and game rules alone.
Open the Rain House menu at the top left to recall the last event, save (F6) or load (F9).
Choose Crowd in the rain. Press Space for rain, left-click to ring the bell and right-click to stop
one person. Tab changes how events are delivered. Home returns to the cabin."""
PLAYER_GUIDE = f"""# 雨夜小屋 · 北湾雨市 · 渡口 | Rain House · Rain Market · Ferry | GameCue AI {VERSION} · Windows x64

解压整个文件夹，双击 `GameCueAI.exe`。在小屋选“递给我一把伞”，点击红伞、锁柜，再确认。点击“去渡口”。等模型就绪后，问阿岑“过河多少钱？”。
切到“带路”，输入“领路到码头”先看小林的建议。点“走到码头”才会移动，点“立即停下”可随时打断。
也可先选伞，中途问“明天早上吃什么”，再说“递给我离它近的那一把”。点“试送柴”后方向键可打断。
本版包含中英文 BGE 向量模型和问答、带路分类器，在本机选择预写台词和目的地。包内没有生成式模型。

Extract the entire folder and launch `GameCueAI.exe`. Select English at the top right.
Try “Bring an umbrella”, ask about breakfast, then say “Closest to you”.
Choose Carry logs to try a delivery and interrupt it with an arrow key. Open Ferry.
Once ready, ask “How much is the fare?”. In Guide, type “Walk toward the ferry” for a preview.
Click “Walk to the pier” to move or “Stop” to interrupt. This offline build uses two BGE encoders
and trained classifiers to choose authored lines and destinations. No generative model is included.

{MARKET_GUIDE}

LSM · 部分开发使用 AI 辅助 / Developed with partial AI assistance · [Apache-2.0](Licenses/LICENSE) ·
[NOTICE](Licenses/NOTICE) · [第三方组件 / Third parties](Licenses/THIRD-PARTY.md) ·
[模型 / Models](Licenses/Models/Models.txt)
""".encode("utf-8")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def checked(path):
    info = path.lstat()
    if path.is_symlink() or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError(f"Link or junction in release input: {path}")
    return path


def inventory(folder, required, optional=()):
    """Fail closed on extra files in a distributor's payload, including the notices folder."""
    names = set()

    def visit(directory):
        for path in checked(directory).iterdir():
            name = path.relative_to(folder).as_posix()
            if checked(path).is_dir() and any(item.startswith(name + "/") for item in required):
                visit(path)
            elif path.is_file() and path.stat().st_size and (name in required or name in optional):
                names.add(name)
            else:
                raise ValueError(f"Unexpected or empty release input: {path}")

    visit(folder)
    if required - names:
        raise ValueError(f"Missing files in {folder}: {sorted(required - names)}")
    return {name: folder / name for name in names}


def check_fit(files, sources):
    """Bind this release to the recorded quantized encoders and the two bilingual heads."""
    training = json.loads(TRAINING.read_text("utf-8"))
    origins = json.loads(sources.read_text("utf-8"))
    bundle = json.loads(files["bundle.json"].read_text("utf-8"))
    profile = json.loads(files["profile.json"].read_text("utf-8"))
    models = []
    for slot, (lang, name, precision) in enumerate((("zh", "intent.gguf", "Q4_K_M"), ("en", "peer1.gguf", "Q8_0"))):
        record = training["models"][slot]
        if record["selected"] != precision or origins[lang]["sha256"] != record["sourceSha256"]:
            raise ValueError(f"Unexpected source or quantization for {lang}")
        candidate, = (c for c in record["candidates"] if c["precision"] == precision)
        path = files[name]
        if path.stat().st_size != candidate["bytes"] or digest(path) != candidate["sha256"]:
            raise ValueError(f"Expected the recorded {precision} encoder in {name}")
        models.append({"file": name, "bytes": candidate["bytes"], "sha256": candidate["sha256"]})
    expected = {"version": 1, "runtime": "llama.cpp", "storage": "packed", "intent": models[0],
                "threads": bundle.get("threads"),
                "profile": {"bytes": files["profile.json"].stat().st_size, "sha256": digest(files["profile.json"]),
                            "peers": models[1:]}}
    if type(bundle.get("threads")) is not int or bundle["threads"] not in (1, training["threadsPerEncoder"]):
        raise ValueError("Unexpected reference CPU configuration.")
    if bundle != expected or profile["models"] != [model["sha256"] for model in models]:
        raise ValueError("Bundle, encoder order or trained profile mismatch")

    # Fitting runs measure CPU costs independently. Compare every other byte with the published
    # experiment, replacing only the four timing arrays in memory. Ship the original profile.
    for task in ("ferry.ask", "ferry.guide"):
        for lang in ("zh-CN", "en"):
            plan = profile["tasks"][task]["plans"][lang]
            if len(plan["costUs"]) != 2 or any(type(t) is not int or t <= 0 for t in plan["costUs"]):
                raise ValueError("Invalid encoder timing")
            plan["costUs"] = training["routing"][task][lang]["costUs"]
    reference = (json.dumps(profile, ensure_ascii=False, indent=2) + "\n").encode()
    if hashlib.sha256(reference).hexdigest() != training["profile"]["sha256"]:
        raise ValueError("Trained heads or scene bindings differ from the recorded ferry experiment")


def guide():
    code = (ROOT / "docs/GODOT-QUICKSTART.md").read_text("utf-8").split("```gdscript\n")[1].split("\n```")[0]
    return f"""# 雨夜小屋 · 北湾雨市 · 渡口 | Rain House · Rain Market · Ferry | GameCue AI {VERSION}

LSM · 部分开发使用 AI 辅助 / Developed with partial AI assistance · Windows x64 · Godot 4.8

## 先跑示例

解压整个目录，在 Godot 4.8 项目管理器中导入 `project.godot`。等编辑器完成首次索引，再按 F5。
先选“递给我一把伞”，点红伞，再点红伞柜上锁，确认。代码见 demo/cabin_world.gd。
选“递给我一把伞”，中途问“明天早上吃什么”，再说“递给我离它近的那一把”。点击“试送柴”体验送柴，方向键可接管。
Ask for an umbrella, ask about breakfast, then choose “Closest to you”. Try Carry logs and interrupt with the arrow keys.
点“去渡口”。等模型就绪，输入“过河多少钱？”试试船费回答。在“带路”页输入“领路到码头”，先看建议，
点“走到码头”才会出发。“立即停下”会打断移动。右上角可切换语言。

本包离线运行，包含中、英文两个 BGE 向量模型及独立的问答和带路分类器。
回答从已有台词中选择，包内没有生成式模型。首次启动会在当前用户的游戏数据目录缓存权重。
训练批次间的 CPU 耗时估计可能不同。实际文件摘要见 `gamecue/bundle.json`。

{MARKET_GUIDE}

小屋对话与记录见 `demo/companion_session.gd` 和 `demo/room_history.gd`。跨工程动作示例见 [CUEPACK](docs/CUEPACK.md)。
See [CUEPACK](docs/CUEPACK.md) to reuse one gesture in multiple scenes. The sample head uses synthetic inputs.

## 接到自己的场景

1. 关闭编辑器，先备份重名文件。把 `addons/gamecue_ai/`、`gamecue/` 和 `Licenses/` 按原路径复制到工程根目录。
   试用下方示例还需复制 `data/ferry.json` 和 `data/ferry.en.json`。保留自己的 project.godot。
2. 重新打开，等待导入完成，在项目设置的插件页启用 GameCue AI。自动加载项应只有一个 `GameCueAI`。
3. 建一个 Label 场景，挂上下方脚本并按 F6。取消勾选 english 切换中文。改动台词或目标后需重新训练。
   带路逻辑见 `demo/ferry.gd` 和 `demo/guide.gd`。确认时由游戏重新检查角色、版本和目标。

## Run or integrate

Extract the entire folder. Import `project.godot` into Godot 4.8, wait for indexing and press F5.
Switch to English at the top right. Try asking for an umbrella, pick red, lock the case and confirm.
Click Ferry. After the models load, ask “How much is the fare?”.
Under Guide, enter “Walk toward the ferry”. Preview the suggestion, click “Walk to the pier”, then “Stop”.
The two offline BGE encoders drive separate answer and movement classifiers. Dialogue comes from authored
lines. No generative model is included. First launch caches the weights in the game's user data folder.
In Guide, click Style to replay the greeting with a different reaction. Edit the rules in
`data/edge/personality.json` and the authored offsets or recorded curves in `motion.json` and `clips.json`.
在带路界面点「反应」切换风格并重播问候。三个 JSON 文件都在 data/edge 目录。
CPU cost estimates vary by training run. See `gamecue/bundle.json` for this build's digests.

To try a separate project, close the editor, back up conflicts and copy `addons/gamecue_ai/`, `gamecue/`
and `Licenses/` into its root. Keep your own project.godot. Copy both ferry JSON files into `data/`.
Reopen, wait for import, enable GameCue AI under Project Settings → Plugins and check for one GameCueAI
autoload. Attach this script to a Label and press F6. Toggle english in the Inspector. Refit after changing
routes or targets. Check actor, revision and destination again before confirming movement.

```gdscript
{code}
```

## Windows x64 导出 / Export

安装匹配的导出模板，Windows Desktop 导出时在非资源文件过滤器中包含 `*.json,*.gguf,*.cuepack`。
把 `addons/gamecue_ai/native/` 下所有 DLL 和整个 `Licenses/` 放在导出的 EXE 旁。请用新目录测试。

Install matching Godot export templates. Include `*.json,*.gguf,*.cuepack` as non-resource files in Windows Desktop.
Keep all DLLs from `addons/gamecue_ai/native/` and the entire `Licenses/` folder beside the EXE.
Test from a fresh folder. If the native extension fails to load, check the editor version, DLLs and paths.

## 许可和署名 / Credits

GameCue AI © 2026 LSM · [Apache-2.0](Licenses/LICENSE) · [NOTICE](Licenses/NOTICE) ·
[第三方组件 / Third parties](Licenses/THIRD-PARTY.md) · [模型来源 / Models](Licenses/Models/Models.txt)
""".encode("utf-8")


def demo_config(source):
    # A second export can start from an already versioned demo. Normalize only
    # the version in memory, then authenticate the entire recorded project.
    config = source.read_bytes()
    original = b'config/version="0.6.0"'
    release = f'config/version="{VERSION}"'.encode("ascii")
    recorded = config.replace(release, original, 1)
    if hashlib.sha256(recorded).hexdigest() != "9a64cf65e31de18c934957cd733bff45037ad42f818d189f417f58f72b78206d":
        raise ValueError("Unexpected change in the recorded Rain House project")
    if recorded.splitlines().count(original) != 1:
        raise ValueError("Expected the recorded Rain House project version")
    return recorded.replace(original, release, 1)


def project_sources():
    # Only reviewed scene files. Never take plugin scripts, editor state or export secrets from a fit run.
    godot = ROOT / "godot"
    names = {"demo/lookout.tscn", "demo/lookout.gd", "demo/lookout_room.gd", "demo/lookout_art.gd",
             "demo/cabin.tscn", "demo/cabin.gd", "demo/cabin_art.gd", "demo/cabin_world.gd",
             "demo/adaptive_session.gd", "demo/refined_session.gd", "demo/responsive_session.gd",
             "demo/scoped_session.gd", "demo/grounded_session.gd", "demo/scene_session.gd", "demo/companion_session.gd",
             "demo/room_history.gd", "data/behavior.json", "data/phrasing.json", "data/turn_model.json",
             "demo/crowd.tscn", "demo/crowd.gd", "demo/crowd_scenario.gd",
             "demo/room_turns.gd", "demo/delivery.gd", "data/relations.json", "data/side_dialogue.json",
             "data/cabin.json", "project.godot", "demo/ferry.tscn", "demo/ferry.gd", "demo/guide.gd",
             "data/edge/image.json", "data/edge/video.json", "data/edge/clips.json",
             "data/edge/motion.json", "data/edge/personality.json"}
    names.update(ADDON + name for name in ("interaction.gd", "smart_object.gd", "affordances.gd",
                                          "adaptive.gd", "adaptive_review.gd", "refined.gd", "turn_model.gd",
                                          "turn_guard.gd", "review_cache.gd", "scope.gd",
                                          "grounded.gd", "role_signals.gd", "role_data.gd", "scene_turns.gd", "scene_data.gd",
                                          "command_language.gd", "live_commands.gd", "scene_reference.gd", "attribute_evidence.gd",
                                          "perception.gd", "perception_sensor_2d.gd", "review_wire.gd",
                                          "review_client.gd", "review_coordinator.gd", "review_plan.gd",
                                          "studio.gd", "studio_plugin.gd",
                                          "actor_journal.gd", "behavior_heads.gd", "crowd.gd", "nav_approach_3d.gd",
                                          "cuepack.gd", "cuepack_schema.gd",
                                          "side_dialogue.gd", "spatial_choice.gd", "local_reader.gd", "approach.gd",
                                          "bundle.gd", "client.gd", "control_checks.gd", "control_access.gd", "frame_policy.gd",
                                          "plugin.cfg", "plugin.gd", "requests.gd", "rules.gd", "specialists.gd",
                                          "micro_motion.gd", "motion_timeline.gd", "motion_clips.gd",
                                          "README.md", "LICENSE.md", "NOTICE.md"))
    for sample in ("ferry", "edge/checks", "edge/control", "edge/gameplay", "edge/search"):
        names.update((f"data/{sample}.json", f"data/{sample}.en.json"))
    names.update(FIRST_SCENE + name for name in FIRST_FILES)
    for folder in (godot / ADDON / "examples", godot / FIRST_SCENE):
        checked(folder)
    names.update([n + ".uid" for n in names if n.endswith(".gd")])
    for folder in (godot, godot / "demo", godot / "addons", godot / ADDON, godot / "data", godot / "data/edge"):
        checked(folder)
    result = {name: checked(godot / name) for name in names}
    demo_config(result["project.godot"])
    if f'version="{VERSION}"' not in result[ADDON + "plugin.cfg"].read_text("utf-8").splitlines():
        raise ValueError("Unexpected Godot plugin version")
    return result


def cuepack_files():
    for folder in ("docs", "examples", "examples/cuepack", "examples/cuepack/source"):
        checked(ROOT / folder)
    names = {"examples/cuepack/" + name for name in CUEPACK_FILES} | {"docs/CUEPACK.md"}
    return {name: checked(ROOT / name) for name in names}


def developer_files():
    return cuepack_files() | {name: checked(ROOT / name) for name in COMMAND_GUIDES}


def project_files():
    files = {**project_sources(), **developer_files(), "README.md": guide()}
    files["project.godot"] = demo_config(files["project.godot"])
    return files


def collect(player, kit):
    notices = {"Licenses/" + n for n in NOTICES}
    game = inventory(player, DLLS | notices | {"GameCueAI.exe", PLAY}, BACKENDS)
    for directory in (kit, kit / "addons", kit / ADDON):
        checked(directory)
    runtime = inventory(kit / NATIVE, DLLS | {"gamecue.gdextension", "LICENSE-LLVM-OpenMP"}, BACKENDS)
    models = inventory(kit / "gamecue", {"bundle.json", "profile.json", "intent.gguf", "peer1.gguf"})
    check_fit(models, game["Licenses/Models/sources.json"])
    # Export can lower the thread count without changing any fitted data. Mirror the verified player.
    live = game["Licenses/model-manifest.json"]
    original = json.loads(models["bundle.json"].read_text("utf-8"))
    deployment = json.loads(live.read_text("utf-8"))
    if deployment != {**original, "threads": deployment.get("threads")}:
        raise ValueError("Player manifest does not match this kit.")
    models["bundle.json"] = live
    check_fit(models, game["Licenses/Models/sources.json"])
    expected = {"Licenses/" + n: ROOT / n for n in ("LICENSE", "NOTICE", "AUTHORS.md")}
    expected.update({PLAY: ROOT / "native/PLAYER.txt", "Licenses/THIRD-PARTY.md": ROOT / "native/THIRD-PARTY.md",
                     "Licenses/OpenMP.txt": runtime["LICENSE-LLVM-OpenMP"],
                     "Licenses/model-manifest.json": models["bundle.json"]})
    if (game.keys() & BACKENDS) != (runtime.keys() & BACKENDS):
        raise ValueError("Player and developer CPU backends differ")
    expected.update({name: runtime[name] for name in runtime if name.endswith(".dll")})
    for name, original in expected.items():
        if digest(game[name]) != digest(original):
            raise ValueError("Re-export the player with the current " + name)
    if game["GameCueAI.exe"].stat().st_size <= sum(p.stat().st_size for p in models.values()):
        raise ValueError("Player cannot contain the fitted payload")
    project = project_files()
    project.update({name: game[name] for name in notices})
    project.update({NATIVE + name: path for name, path in runtime.items()})
    project.update({"gamecue/" + name: path for name, path in models.items()})
    return {**game, "README.md": PLAYER_GUIDE}, project


def archive(target, files):
    with zipfile.ZipFile(target, "x") as output:
        for name, source in sorted(files.items()):
            entry = zipfile.ZipInfo(target.stem + "/" + name)
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            if isinstance(source, bytes):
                output.writestr(entry, source)
            else:
                with source.open("rb") as src, output.open(entry, "w") as dst:
                    shutil.copyfileobj(src, dst, 1024 * 1024)
    with zipfile.ZipFile(target) as saved:
        saved.extractall(target.parent / "fresh")  # Reading every entry also verifies the CRC.
    return target.parent / "fresh" / target.stem


def verify(engine, player, project):
    subprocess.run([sys.executable, ROOT / "tests/verify_specialists.py", "--player", player / "GameCueAI.exe"],
                   check=True)
    # Test only what an existing project installs. quickstart.py supplies its own data/ and project.godot.
    install = project.parent / "install"
    for folder in ("addons", "gamecue"):
        shutil.copytree(project / folder, install / folder)
    subprocess.run([sys.executable, ROOT / "tests/quickstart.py", "--engine", engine, "--kit", install], check=True)
    user = project.parent / "user"
    user.mkdir()
    for args in (("--editor", "--quit"), ("--", "--check-cabin", "--with-encoder"), ("--", "--check-specialists")):
        run = subprocess.run([engine, "--headless", "--path", project, *args], cwd=project,
                             env={**os.environ, "APPDATA": str(user), "LOCALAPPDATA": str(user)},
                             capture_output=True, encoding="utf-8", errors="replace", timeout=120,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        log = run.stdout + "\n" + run.stderr
        if run.returncode or "ERROR:" in log:
            raise RuntimeError(log[-1600:])
        if "--check-cabin" in args:
            if "GAMECUE_HOUSE " not in log:
                raise RuntimeError("Missing Rain House result.")
            cabin = json.loads(log.split("GAMECUE_HOUSE ", 1)[1].splitlines()[0])
            if not cabin["ok"] or len(cabin["model"]) != 2 or not all(t[:2] == [True, "clarify"] for t in cabin["model"]):
                raise RuntimeError("Missing bilingual model-backed shortlists.")
            print("PASS unpacked Rain House", cabin["model"])
    if "GAMECUE_SPECIALISTS " not in log:
        raise RuntimeError("No specialist checks from the unpacked project: " + log[-800:])
    report = json.loads(log.split("GAMECUE_SPECIALISTS ", 1)[1].splitlines()[0])
    if not report["ok"] or len(report["checks"]) != 2 or any(len(row[-1]) != 2 for row in report["checks"]):
        raise RuntimeError("The unpacked ferry project failed its bilingual checks")
    print("PASS unpacked North Bay project", report["checks"])


def package(player, kit, engine, replace=False):
    engine = engine.resolve(strict=True)
    for directory in (OUT.parent, OUT):
        if directory.exists():
            checked(directory)
    paths = [OUT / f"GameCueAI-Windows-{tier}-{VERSION}.zip" for tier in ("Full", "Fitted-Kit")]
    for path in paths:
        if path.exists() or path.is_symlink():
            if not replace or not checked(path).is_file():
                raise FileExistsError(f"{path} already exists. Use --replace to update an existing ZIP.")
    game, project = collect(player, kit)
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as temporary:
        stage = Path(temporary)
        fresh = [archive(stage / p.name, files) for p, files in zip(paths, (game, project))]
        verify(engine, *fresh)
        # Publish only after both archives pass. Keep old files available to roll back a failed pair.
        done = []
        try:
            for path in paths:
                new = stage / path.name
                if replace and path.exists():
                    os.link(checked(path), stage / (path.name + ".old"))
                    new.replace(path)
                else:
                    os.link(new, path)  # Same volume, no clobber on concurrent creation.
                done.append(path)
        except OSError:
            for path in done:
                old = stage / (path.name + ".old")
                if old.exists():
                    old.replace(path)
                else:
                    path.unlink()
            raise
    for path in paths:
        print(path, path.stat().st_size, "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--player", type=Path, required=True, help="Folder exported with --tier intent --fit-kit")
    parser.add_argument("--kit", type=Path, required=True, help="Trusted North Bay fit output containing gamecue/")
    parser.add_argument("--engine", type=Path, required=True, help="Godot 4.8 Windows x64 console executable")
    parser.add_argument("--replace", action="store_true", help="Replace only these two ZIPs after both pass")
    package(**vars(parser.parse_args()))
