"""Adapt the shipped Third Chime or Ferry into a fresh, self-contained sample."""
import argparse
from pathlib import Path
import re
import secrets

HERE = Path(__file__).resolve().parent
CORE = ("StoryAdvisor", "StoryWorker", "LocalStoryWire", "GesturePlayer", "GestureWeights",
        "GestureRecollection")
MODULES = {"GestureDirection": "direction", "GestureHabits": "habits",
           "GestureRetention": "habits/retention", "GestureTendency": "tendency"}


def once(text, old, new):
    """Pin the sample hooks. A different interface should be ported deliberately."""
    if text.count(old) != 1:
        raise ValueError("Unexpected sample revision at " + old[:80])
    return text.replace(old, new)


def chime(files, dev):
    source = dev / "habits/play/sample"

    def read(name):
        return (source / name).read_text("utf-8")

    for filename in ("chime.tscn", "chime_actor.gd"):
        files["samples/" + filename] = (source / filename).read_bytes()
    for part in ("actor", "ink", "art", "page"):
        filename = f"lantern_{part}.gd"
        files["samples/" + filename] = (dev / "DevKit/Godot/samples" / filename).read_bytes()

    slot = once(read("chime_slot.gd"), "gesture_retention.gd", "gesture_performance.gd")
    slot = once(slot, "\treturn Retention.new(", """\tvar settings := Retention.Settings.new()
\tsettings.local_only = true
\tsettings.reserve_ms = 1350
\tsettings.seed = 29
\tfor arg in OS.get_cmdline_user_args():
\t\tif arg == "--story" or arg.begins_with("--story="):
\t\t\tsettings.local_only = false
\treturn Retention.new(""")
    slot = once(slot, '["expressive"])', '["expressive"], settings)')
    files["samples/chime_slot.gd"] = slot.replace("Retention", "GesturePerformance").encode("utf-8")

    scene = once(read("chime.gd"), "gesture_retention.gd", "gesture_performance.gd")
    # In this version the host deliberately chooses local inference or a real worker.
    start = scene.index("# Explicit offline fixture")
    scene = scene[:start] + scene[scene.index("func _ready()", start):]
    scene = once(scene, '\tif not worker.start_provider(_rehearsal):\n\t\tprovider_error = "provider"\n', "")
    scene = once(scene, "const EXPIRY_MS := 2400", "var hand_busy := false")
    scene = once(scene, "KEY_ESCAPE:", 'KEY_H:"hand", KEY_ESCAPE:')
    scene = once(scene, '\t\t"language":', """\t\t"hand":
\t\t\thand_busy = not hand_busy
\t\t\tif not _pose_allowed():
\t\t\t\tcues.interrupt()
\t\t\t\t_ticket = null
\t\t\t\tactor.pose("", 0.0)
\t\t\t\tphase = "blocked"
\t\t"language":""")
    scene = once(scene, 'func _sample(witnessed: bool)', """func _pose_allowed() -> bool:
\treturn not hand_busy or cues.candidate != "index_raise"


func _sample(witnessed: bool)""")
    scene = once(scene, '_ticket = cues.begin(worker, _now, _frame, "", [], EXPIRY_MS)',
                 """var priority := {"index_raise":0 if hand_busy else 900, "small_nod":700}
\t_ticket = cues.begin(worker, _now, _frame, priority, SPEECH_MS,
\t\t"three_rings" if current == 0 else "")""")
    scene = once(scene, "if _ticket != null:\n\t\trequests", "if live_story and _ticket != null:\n\t\trequests")
    scene = once(scene, "_frame, v[0]", "_frame, _pose_allowed(), v[0]")
    scene = once(scene, "cues.confirm_visible(_ticket, _now, _frame)",
                 "cues.confirm_visible(_ticket, _now, _frame, _pose_allowed())")
    files["samples/chime.gd"] = scene.replace("Retention", "GesturePerformance").encode("utf-8")

    page = once(read("chime_ledger.gd"), '"Offline rehearsal", "离线试演 · 固定答复"',
                '"Local habits", "本地习惯 · 无后台请求"')
    page = once(page, "elif not scene.worker.ready", "elif scene.live_story and not scene.worker.ready")
    page = once(page, '"Reply ready · waiting for the accent", "剧情已有答复 · 等待重音"',
                '"Ready for the accent", "动作待定 · 等待重音"')
    page = once(page, '"Profile unavailable · dialogue only", "习惯配置不可用 · 仅台词"',
                '"Pose unavailable · dialogue only", "姿态不可用 · 继续台词"')
    page = once(page, 'const CAPTIONS := {', """const CAPTIONS := {
\t"cooldown":["Cooling down", "动作冷却中"],
\t"budget":["Too little time for the pose", "剩余时间不足"],
\t"tie":["No clear preference", "没有明显偏好"],""")
    page = once(page, 'var note := _word(["Saves the line and Ling’s history", "存档会保留当前台词和阿翎的动作手记"])',
                """var note := (_word(["H · free the hand", "H · 松开右手"]) if scene.hand_busy else
\t\t_word(["H · occupy the hand", "H · 占用右手"]))""")
    files["samples/chime_ledger.gd"] = page.encode("utf-8")
    files["samples/studio.gch"] = (dev / "habits/studio/studio.gch").read_bytes()
    files["project.godot"] = f"""config_version=5
[application]
config/name="The Third Chime"
config/use_custom_user_dir=true
config/custom_user_dir_name="GameCuePerformance-{secrets.token_hex(12)}"
run/main_scene="res://samples/chime.tscn"
[display]
window/size/viewport_width=1440
window/size/viewport_height=810
[rendering]
renderer/rendering_method="gl_compatibility"
""".encode("ascii")


def ferry(files, dev):
    source = dev / "habits/unity/sample"
    motion = (source / "FerryMotion.cs").read_text("utf-8").replace("GestureRetention", "GesturePerformance")
    motion = once(motion, "using System;", "using System;\nusing System.Collections.Generic;")
    motion = once(motion, "string profile, bool allowRepeat)", "string profile, bool allowRepeat, bool localOnly)")
    motion = once(motion, 'new[] { "polite", "direct" });',
                  'new[] { "polite", "direct" },\n                new GesturePerformance.Settings { LocalOnly = localOnly, Seed = 41 });')
    motion = once(motion, "public string Gesture =>", """public bool HandBusy;
        public bool PoseAllowed => !HandBusy || _actor.Candidate != Finger;
        public string Gesture =>""")
    motion = once(motion, "Frame frame, FerryDelivery delivery)", "Frame frame, FerryDelivery delivery, int remainingMs)")
    motion = once(motion, "return Line = _actor.Begin(worker, nowMs, frame);",
                  """var priority = new Dictionary<string, int> { { Finger, HandBusy ? 0 : 900 }, { Nod, 700 } };
            return Line = _actor.Begin(worker, nowMs, frame, priority, remainingMs);""")
    motion = once(motion, "_frame, _delivery.Emphasis", "_frame, PoseAllowed, _delivery.Emphasis")
    motion = once(motion, "_actor.ConfirmVisible(line, _sampleMs, _frame)",
                  "_actor.ConfirmVisible(line, _sampleMs, _frame, PoseAllowed)")
    files["FerryMotion.cs"] = motion.encode("utf-8")

    skin = (source / "GameCueFerry.cs").read_text("utf-8")
    skin = once(skin, "bool allowRepeat = false;", """bool allowRepeat = false;
        [Tooltip("Bypass story review. Select before Play Mode.")]
        [SerializeField] bool localOnly = false;
        bool _localOnly, _handBusy;
        public bool HandBusy
        {
            get => _handBusy;
            set
            {
                _handBusy = value;
                if (_motion == null) return;
                _motion.HandBusy = value;
                if (!_motion.PoseAllowed) Interrupt();
            }
        }""")
    skin = once(skin, "allowRepeat == _repeat;", "allowRepeat == _repeat && localOnly == _localOnly;")
    skin = once(skin, "_repeat = allowRepeat;", "_repeat = allowRepeat;\n            _localOnly = localOnly;")
    skin = once(skin, "profile.text, allowRepeat);",
                "profile.text, allowRepeat, localOnly) { HandBusy = _handBusy };")
    skin = once(skin, "Frame frame, FerryDelivery delivery)", "Frame frame, FerryDelivery delivery, int remainingMs)")
    skin = once(skin, "_motion.Begin(worker, Now, frame, delivery);",
                "_motion.Begin(worker, Now, frame, delivery, remainingMs);")
    files["GameCueFerry.cs"] = skin.encode("utf-8")
    files["studio.txt"] = (dev / "habits/studio/studio.gch").read_bytes()


def build(dev, out, engine):
    gd = engine == "godot"
    if not gd and engine != "unity":
        raise ValueError("Choose godot or unity")
    kit = dev / "DevKit"
    sdk = kit / ("Godot/addons/gamecue_reader" if gd else "CSharp/Runtime")
    destination = "addons/gamecue_reader/" if gd else "Runtime/"
    files = {}
    sources = {stem: sdk for stem in CORE}
    sources.update({stem: dev / module / "runtime" for stem, module in MODULES.items()})
    sources["GesturePerformance"] = HERE.parent / "runtime"
    for stem, folder in sources.items():
        name = re.sub(r"(?<!^)([A-Z])", r"_\1", stem).lower() + ".gd" if gd else stem + ".cs"
        files[destination + name] = (folder / name).read_bytes()
    for name in ("LICENSE.txt", "NOTICE.txt"):
        files[name] = ((sdk if gd else sdk.parent) / name).read_bytes()
    for part in ("acting", "gesture"):
        files[f"NOTICE-{part}.txt"] = (kit / part / "NOTICE").read_bytes()
    (chime if gd else ferry)(files, dev)
    out.mkdir(exist_ok=False, parents=True)
    for name, data in files.items():
        path = out / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(data)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--developer", type=Path, default=HERE.parents[1])
    p.add_argument("--engine", choices=["godot", "unity"], required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    try:
        build(args.developer.resolve(strict=True), args.out, args.engine)
    except (OSError, ValueError) as error:
        p.error(str(error))
    print(args.out.resolve())
