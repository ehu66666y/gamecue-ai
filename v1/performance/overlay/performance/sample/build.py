"""Adapt the shipped Third Chime or Ferry into a fresh, self-contained sample."""
import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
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
    # Classify a repeat before releasing the current rotation or claiming a
    # worker. Let the runtime handle revocations on a same-revision replay.
    motion = once(motion, "        public Ticket Begin(", """        internal bool HandleRepeat(Frame frame, int remainingMs)
        {
            if (Line == null) return false;
            if (_frame.Speaker != frame.Speaker || frame.Revision < _frame.Revision) return true;
            if (frame.Revision > _frame.Revision) return false;
            var priority = new Dictionary<string, int> { { Finger, HandBusy ? 0 : 900 }, { Nod, 700 } };
            _actor.Begin(null, _sampleMs, frame, priority, remainingMs);
            RetireIfDone();
            return true;
        }

        public Ticket Begin(""")
    motion = once(motion, "            Interrupt();\n            if (!delivery.Valid) return null;",
                  """            if (HandleRepeat(frame, remainingMs)) return null;
            Interrupt();
            if (!delivery.Valid) return null;""")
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
    skin = once(skin, "            Interrupt();\n            StartError = !Ready",
                """            if (Ready && _motion.HandleRepeat(frame, remainingMs))
            {
                if (Line == null || !CanAct()) Interrupt();
                return null;
            }
            Interrupt();
            StartError = !Ready""")
    skin = once(skin, "A new line always replaces the old one, even on a skip.",
                "A newer line for this speaker replaces the old one, even on a skip.")
    skin = once(skin, "_motion.Begin(worker, Now, frame, delivery);",
                "_motion.Begin(worker, Now, frame, delivery, remainingMs);")
    files["GameCueFerry.cs"] = skin.encode("utf-8")
    files["studio.txt"] = (dev / "habits/studio/studio.gch").read_bytes()


def kit_module(dev, name):
    # Load code only from the trusted assembled developer kit. The input folder
    # and generated overlay are always data, never import paths.
    path = dev / name
    if path.resolve(strict=True) != path.absolute() or not path.is_file():
        raise ValueError("Expected a regular Developer module")
    ledger = (dev / "SHA256SUMS.txt").read_text("utf-8").splitlines()
    if sha256(path.read_bytes()).hexdigest() + "  " + name not in ledger:
        raise ValueError("Changed Developer module " + name)
    return runpy.run_path(str(path))


def checked_pin(model, pin, purpose):
    if model is None and pin is None:
        return None
    if model is None or not isinstance(pin, str) or not re.fullmatch("[0-9A-Fa-f]{64}", pin):
        raise ValueError("Supply " + purpose + " and its trusted SHA-256 together")
    return pin.lower()


def bind_motion(files, dev, api, gd, source, pin):
    """Extract only GCG1 data. Do not copy or evaluate text from an overlay."""
    raw = api["_read"](source, 512)
    if raw.startswith(b"extends "):
        match = re.fullmatch(rb'extends RefCounted\n## Local GCG1 ([0-9a-f]{64})\n'
                             rb'const DATA := "([A-Za-z0-9+/]{188})"\n', raw)
        if not match or match[1].decode("ascii") != pin:
            raise ValueError("Expected swap's unmodified gesture_weights.gd")
        raw = base64.b64decode(match[2], validate=True)
    if len(raw) != 141 or sha256(raw).hexdigest() != pin:
        raise ValueError("GCG1 digest or size mismatch")
    if kit_module(dev, "adaptation/catalog.py")["small"](raw)["role"] != "motion":
        raise ValueError("Expected a GCG1 motion model")
    encoded = base64.b64encode(raw).decode("ascii")
    if gd:
        files["addons/gamecue_reader/gesture_weights.gd"] = (
            f'extends RefCounted\n## Local GCG1 {pin}\nconst DATA := "{encoded}"\n').encode("ascii")
    else:
        files["Runtime/GestureWeights.cs"] = (
            f"// Local GCG1 {pin}\nnamespace LSM.GameAI\n{{\n"
            "    internal static class GestureWeights\n    {\n"
            f'        internal const string Data = "{encoded}";\n    }}\n}}\n').encode("ascii")


# A replacement can share an executable with many other models. Pin the small
# manifest and GCS1 record too. The worker checks the large model off-thread.
GD_BINDING = r'''extends RefCounted

const MANIFEST := "@manifest@"
const MODEL_SEAL := "@model_seal@"@delivery@


static func _matches(path: String, limit: int, digest: String) -> bool:
    var file := FileAccess.open(path, FileAccess.READ)
    if file == null or file.get_length() == 0 or file.get_length() > limit:
        return false
    var hasher := HashingContext.new()
    return (hasher.start(HashingContext.HASH_SHA256) == OK
        and hasher.update(file.get_buffer(file.get_length())) == OK and hasher.finish().hex_encode() == digest)


static func matches(directory: String) -> bool:
    if directory.is_empty():
        var base := OS.get_executable_path().get_base_dir()
        if OS.has_feature("editor"):
            base = ProjectSettings.globalize_path("res://")
        directory = base.path_join("GameCueStory")
    var path := directory.replace("\\", "/")
    if OS.get_name() != "Windows" or path.length() < 3 or path.substr(1, 2) != ":/":
        return false
    return (_matches(path.path_join("manifest.json"), 8192, MANIFEST)
        and (MODEL_SEAL.is_empty() or _matches(path.path_join("StoryModel.sha256"), 81, MODEL_SEAL)))
'''


CS_BINDING = r'''using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using LSM.GameAI;

namespace GameCueSamples
{
    // Host-owned worker. Call Start once and wait for Ready before offering a line.
    public static class GameCueStoryBinding
    {
        public const string WorkerSha256 = "@worker@";
        public const string ManifestSha256 = "@manifest@";
        public const string ModelSealSha256 = "@model_seal@";@delivery@

        static bool Matches(string path, int limit, string pin)
        {
            using (var file = File.OpenRead(path))
            using (var sha = SHA256.Create())
            {
                if (file.Length < 1 || file.Length > limit) return false;
                return string.Equals(BitConverter.ToString(sha.ComputeHash(file)).Replace("-", ""),
                    pin, StringComparison.OrdinalIgnoreCase);
            }
        }

        public static bool Start(StoryWorker worker, string directory)
        {
            if (!RuntimeInformation.IsOSPlatform(OSPlatform.Windows) ||
                worker == null || string.IsNullOrEmpty(directory) || directory.Length < 3 ||
                directory[1] != ':' || (directory[2] != '\\' && directory[2] != '/')) return false;
            try
            {
                return Matches(Path.Combine(directory, "manifest.json"), 8192, ManifestSha256) &&
                    (string.IsNullOrEmpty(ModelSealSha256) ||
                        Matches(Path.Combine(directory, "StoryModel.sha256"), 81, ModelSealSha256)) &&
                    @start@;
            }
            catch (Exception e) when (e is IOException || e is UnauthorizedAccessException ||
                e is ArgumentException || e is NotSupportedException || e is System.Security.SecurityException)
            {
                return false;
            }
        }
    }
}
'''


def read_delivery(api, source, pin):
    """Match LocalStoryWire's GCVM1 contract before emitting any sample files."""
    raw = api["_read"](source, 163840)
    if sha256(raw).hexdigest() != pin:
        raise ValueError("--delivery-sha256 does not match the delivery table")
    lines = raw.split(b"\n", 4098)
    if not 3 <= len(lines) <= 4098 or lines[0] != b"GCVM1" or lines[-1]:
        raise ValueError("Expected GCVM1 with 1 to 4096 rows and a final LF")
    previous = b""
    for number, line in enumerate(lines[1:-1], 2):
        row = re.fullmatch(rb"([A-Za-z0-9_.-]{1,32})\t[+?-]", line)
        if not row or row[1] <= previous:
            raise ValueError(f"Invalid, duplicate or unsorted GCVM1 marker at line {number}")
        previous = row[1]
    return raw.decode("ascii")


def bind_story(files, gd, api, story, pin, out, accent, table, table_pin):
    folder = api["_local"](story)
    if out.resolve().is_relative_to(folder):
        raise ValueError("Keep the sample outside the verified story folder")
    result = api["verify_story"](folder, expected_manifest_sha256=pin)
    worker = result["workerSha256"]
    seal = result.get("modelSealSha256", "")
    if (not result["verified"] or result["manifestSha256"] != pin or
            (pin == api["MANIFEST_SHA"] and (worker != api["WORKER_SHA"] or seal)) or
            (pin != api["MANIFEST_SHA"] and (worker != api["ADAPTER_SHA"] or not seal)) or
            not all(re.fullmatch("[0-9a-f]{64}", item)
                    for item in [worker, result["modelSha256"], *([seal] if seal else [])])):
        raise ValueError("Unexpected story binding")
    # Strict ASCII markers plus escaped tabs and LFs are portable to both engines.
    declarations = ""
    if gd:
        target, template = "samples/story_binding.gd", GD_BINDING
        start = "worker.start_accent(directory, SEAL)" if accent else "worker.start(directory, SEAL)"
        if table:
            declarations = f'\nconst DELIVERY_SHA256 := "{table_pin}"\nconst DELIVERY := {json.dumps(table)}'
            start = "worker.start_directed(directory, SEAL, StoryBinding.DELIVERY, StoryBinding.DELIVERY_SHA256)"
        scene = files["samples/chime.gd"].decode("utf-8")
        scene = once(scene, 'const SEAL := "' + api["WORKER_SHA"] + '"',
                     'const SEAL := "' + worker + '"\nconst StoryBinding := preload("story_binding.gd")')
        scene = once(scene, "if not worker.start(directory, SEAL):",
                     'if not StoryBinding.matches(directory):\n\t\t\t\tprovider_error = "checksum"\n'
                     f'\t\t\telif not {start}:')
        files["samples/chime.gd"] = scene.encode("utf-8")
    else:
        target, template = "GameCueStoryBinding.cs", CS_BINDING
        start = "worker.StartAccent(directory, WorkerSha256)" if accent else "worker.Start(directory, WorkerSha256)"
        if table:
            declarations = (f'\n        public const string DeliverySha256 = "{table_pin}";\n'
                            f'        internal const string Delivery = {json.dumps(table)};')
            start = "worker.StartDirected(directory, WorkerSha256, Delivery, DeliverySha256)"
        template = once(template, "@start@", start)
    template = once(template, "@delivery@", declarations)
    files[target] = template.replace("@manifest@", pin).replace("@worker@", worker).replace(
        "@model_seal@", seal).encode("ascii")
    return {k: result[k] for k in ("manifestSha256", "workerSha256", "modelSha256", "modelSealSha256")
            if k in result}


def bind(files, dev, out, engine, story, manifest_sha256, motion, motion_sha256,
         accent, delivery, delivery_sha256):
    manifest = checked_pin(story, manifest_sha256, "--story")
    gesture = checked_pin(motion, motion_sha256, "--motion")
    table_pin = checked_pin(delivery, delivery_sha256, "--delivery")
    if (accent or table_pin) and not manifest:
        raise ValueError("--accent and --delivery require --story and --manifest-sha256")
    api = kit_module(dev, "autostory/autostory.py")
    record = {"format": "gamecue.sample-binding.1", "engine": engine}
    gd = engine == "godot"
    table = read_delivery(api, delivery, table_pin) if table_pin else None
    if table:
        record["review"] = "directed"
        record["delivery"] = {"format": "GCVM1", "sha256": table_pin, "rows": table.count("\n") - 1}
    elif accent:
        record["review"] = "accent"
    if gesture:
        bind_motion(files, dev, api, gd, motion, gesture)
        record["motion"] = {"format": "GCG1", "sha256": gesture}
    if manifest:
        record["story"] = bind_story(files, gd, api, story, manifest, out, accent, table, table_pin)
    files["binding.json"] = (json.dumps(record, sort_keys=True, indent=2) + "\n").encode("ascii")


def build(dev, out, engine, *, story=None, manifest_sha256=None, motion=None, motion_sha256=None,
          accent=False, delivery=None, delivery_sha256=None):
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
    if accent or any(x is not None for x in (story, manifest_sha256, motion, motion_sha256,
                                             delivery, delivery_sha256)):
        bind(files, dev, out, engine, story, manifest_sha256, motion, motion_sha256,
             accent, delivery, delivery_sha256)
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
    p.add_argument("--story", type=Path, help="Prepared local GameCueStory folder, never copied")
    p.add_argument("--manifest-sha256", help="Trusted manifest digest from the story build")
    p.add_argument("--accent", action="store_true", help="Use one-gesture Accent review with a pinned --story")
    p.add_argument("--delivery", type=Path, metavar="FILE",
                   help="Embed a GCVM1 tone table with a pinned --story (implies --accent)")
    p.add_argument("--delivery-sha256", help="Trusted digest of the exact GCVM1 bytes")
    p.add_argument("--motion", type=Path, help="GCG1 bytes or swap's generated gesture_weights.gd")
    p.add_argument("--motion-sha256", help="Trusted digest of the 141-byte GCG1 model")
    args = p.parse_args()
    try:
        build(args.developer.resolve(strict=True), args.out, args.engine,
              story=args.story, manifest_sha256=args.manifest_sha256,
              motion=args.motion, motion_sha256=args.motion_sha256,
              accent=args.accent, delivery=args.delivery, delivery_sha256=args.delivery_sha256)
    except (OSError, ValueError) as error:
        p.error(str(error))
    print(args.out.resolve())
