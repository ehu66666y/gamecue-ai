"""Check the store artifact. Supply --engine to install it into a blank Godot 4.8 project."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import store_addon as store

ENGINE = None
CAPTURES = None
SCENE = "res://addons/gamecue_ai/examples/first_scene/first_scene.tscn"
PROJECT = '''config_version=5
[application]
config/name="GameCue blank install"
[editor_plugins]
enabled=PackedStringArray("res://addons/gamecue_ai/plugin.cfg")
[display]
window/size/viewport_width=1280
window/size/viewport_height=720
[rendering]
renderer/rendering_method="gl_compatibility"
'''

# Exercise actual GUI hit testing, the plugin's receipt ledger and the host inventory.
DRIVER = r'''extends SceneTree
const LiveCommands := preload("res://addons/gamecue_ai/live_commands.gd")
const SceneTurns := preload("res://addons/gamecue_ai/scene_turns.gd")
const Grounded := preload("res://addons/gamecue_ai/grounded.gd")
const Refined := preload("res://addons/gamecue_ai/refined.gd")
const TurnModel := preload("res://addons/gamecue_ai/turn_model.gd")
var scene
var count := 0
var failures := 0

func _initialize() -> void:
    run.call_deferred()

func check(ok: bool, what: String) -> void:
    count += 1
    if not ok:
        failures += 1
        printerr("FAIL: ", what)

func click(key: String) -> void:
    var target := scene.get_node("Stage/" + key) as Button
    check(target.visible and not target.disabled, "enabled " + key)
    for down in [true, false]:
        var event := InputEventMouseButton.new()
        event.button_index = MOUSE_BUTTON_LEFT
        event.pressed = down
        event.position = target.get_global_rect().get_center()
        event.global_position = event.position
        root.push_input(event, true)
        await process_frame
    target.release_focus()

func capture(suffix: String) -> void:
    var folder := OS.get_environment("GAMECUE_FIRST_CAPTURE")
    if folder.is_empty():
        return
    await RenderingServer.frame_post_draw
    var image := root.get_texture().get_image()
    check(image.get_size() == Vector2i(1280, 720), "screenshot dimensions")
    check(image.get_pixel(42, 42) != image.get_pixel(989, 42), "scene and paper rendered")
    check(image.save_png(folder.path_join("first-" + suffix + ".png")) == OK, "saved " + suffix)

func check_commands() -> void:
    var commands := LiveCommands.new()
    check(commands.configure({"scan":["scan", "扫描"], "paint":["paint", "涂色"]}), "custom verbs configured")
    var room := {"actor":"bot", "revision":1, "items":[
        {"id":"item.1", "generation":2, "label":"Mint box", "names":["mint", "薄荷箱"],
            "verbs":["scan"], "tags":[], "distance":2, "alignment":0},
        {"id":"item.2", "generation":1, "label":"Amber box", "names":["amber", "琥珀箱"],
            "verbs":["paint"], "tags":[], "distance":5, "alignment":0}]}
    var applied := []
    var guard := func(_command: Dictionary) -> String: return ""
    var apply := func(command: Dictionary) -> bool:
        applied.append([command.verb, command.target])
        return true
    var first := commands.ask("扫描薄荷箱", room, 0)
    check(first.can_confirm and first.target == "item.1", "preview using the game's own names")
    var chosen := commands.ask("paint amber", room, 1)
    check(not commands.confirm(first.token, room, 1, guard), "obsolete confirmation rejected")
    check(commands.confirm(chosen.token, room, 2, guard) and applied.is_empty(), "confirm before effect")
    check(commands.settle(chosen.token, room, 3, guard, apply), "settle an authorized command")
    check(applied == [["paint", "item.2"]], "only the chosen target was affected")

func run() -> void:
    check(root.has_node("GameCueAI"), "autoload from editor activation")
    check(not FileAccess.file_exists("res://data/turn_model.json"), "no demo model in the install")
    check_commands()
    for name in ["review_cache", "turn_guard", "scope"]:
        var helper := load("res://addons/gamecue_ai/" + name + ".gd") as GDScript
        check(helper != null and helper.can_instantiate(), name + " available in an empty project")
    var model := TurnModel.new()
    check(model.predict("red").is_empty() and not model.load_profile(), "missing model is optional")
    check(model.predict("red").is_empty(), "unloaded model stays silent")
    var context := {"actor":"mei","revision":1,"choosing":true,"targets":[
        {"id":"red","aliases":["red"],"actor_distance":2.0,"player_distance":6.0,"x":5},
        {"id":"blue","aliases":["blue"],"actor_distance":6.0,"player_distance":2.0,"x":-4}]}
    var planner := Refined.new()
    var preview := planner.decide("red", context)
    check(preview.decision=="propose" and preview.target=="red" and preview.requires_confirmation,
        "authored choice remains a preview without a model")
    check(planner.decide("取消", context).decision=="cancel", "cancel without a model")
    var grounded := Grounded.new()
    var choice := grounded.decide("red", context)
    check(choice.decision=="propose" and choice.target=="red" and choice.requires_confirmation,
        "Grounded resolves a host choice without demo data")
    var stop := grounded.decide("取消", context)
    check(stop.decision=="cancel" and stop.target=="" and not stop.requires_confirmation,
        "Grounded cancellation clears the target")
    var speaker := SceneTurns.new()
    var near := speaker.decide("递给我离你近的那把", context)
    check(near.decision=="propose" and near.target=="red" and near.requires_confirmation,
        "Scene uses the supplied distance, including inside a fresh game")
    check(speaker.decide("Do not continue.", context).decision=="cancel", "Scene understands withdrawal")
    scene = load("res://addons/gamecue_ai/examples/first_scene/first_scene.tscn").instantiate()
    root.add_child(scene)
    await process_frame
    for lang in ["en", "zh"]:
        if lang == "zh":
            await click("locale")
        check(scene.zh == (lang == "zh"), "language switch")
        check(scene.buttons.confirm.disabled and scene.held == "", "initial gate")
        await click("ask")
        check(scene.order.state == "clarify" and scene.buttons.confirm.disabled, "two options")
        var token: String = scene.order.token
        await click("breakfast")
        check(scene.labels.line.text.contains("粥" if scene.zh else "porridge"), "breakfast line")
        check(scene.order.state == "clarify" and scene.order.token == token, "aside preserves request")
        await click("near")
        check(scene.order.target == "red" and scene.order.token == token and scene.held == "", "near red preview")
        check(not scene.buttons.confirm.disabled and scene.labels.status.text.contains("朱红" if scene.zh else "Vermilion"), "localized preview")
        await capture(lang)
        await click("swap")
        check(scene.order.target == "red" and scene.held == "", "no silent retarget")
        await click("confirm")
        check(scene.order.state == "blocked" and scene.order.reason == "moved", "stale generation blocked")
        check(scene.held == "" and scene.buttons.confirm.disabled, "blocked without transfer")
        await click("near")
        check(scene.order.target == "blue" and scene.order.token != token, "reacquire nearest")
        await click("stop")
        check(scene.order.state == "cancelled" and scene.buttons.confirm.disabled and scene.held == "", "manual stop")
        await click("red_canopy")
        check(scene.order.target == "red" and scene.order.state == "preview", "click umbrella canopy")
        await click("breakfast")
        check(scene.order.state == "preview" and scene.order.target == "red", "preserve preview")
        await click("blue")
        check(scene.order.target == "blue" and scene.order.state == "preview", "manual change")
        await click("confirm")
        check(scene.order.state == "succeeded" and scene.order.reason == "verified", "verified receipt")
        check(scene.held == "blue" and scene.buttons.confirm.disabled and not scene.buttons.blue.visible, "blue moved into bag")
        check(scene._rows().size() == 1 and scene._rows()[0].id == "red", "exact inventory")
        check(scene.book.receipt("mei", token).state == "blocked", "earlier receipt unchanged")
        scene.buttons.confirm.pressed.emit()
        check(scene.order.state == "succeeded" and scene._rows().size() == 1, "duplicate has no effect")
        await click("reset")
        check(scene.held == "" and scene._rows().size() == 2 and scene.book.receipt("mei", token).is_empty(), "fresh world")
    print("GAMECUE_STORE checks=", count, " failures=", failures)
    quit(1 if failures else 0)
'''


class StoreTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()
        self.artifact = store.build(self.work / "addon.zip")

    def test_layout(self):
        self.assertTrue(store.verify(self.artifact))
        with zipfile.ZipFile(self.artifact) as archive:
            self.assertIsNone(archive.testzip())
            self.assertIn(SCENE.removeprefix("res://"), archive.namelist())
            for name in archive.namelist():
                self.assertRegex(name, r"^addons/gamecue_ai/(?:[a-z_0-9]+\.gd(?:\.uid)?|"
                                       r"(?:README|LICENSE|NOTICE)\.md|plugin\.cfg|icon\.svg|"
                                       r"examples/first_scene/(?:first_scene\.tscn|(?:first_scene|ferry_art)\.gd(?:\.uid)?))$")
            for name in ["studio_plugin.gd", "studio.gd", "adaptive.gd", "adaptive_review.gd", "refined.gd",
                         "turn_model.gd", "turn_guard.gd", "review_cache.gd", "scope.gd",
                         "plugin.gd", "client.gd", "plugin.cfg", "README.md", "LICENSE.md", "NOTICE.md"]:
                self.assertEqual(archive.read(store.PREFIX + name), (ROOT / "godot" / store.PREFIX / name).read_bytes())
            for stem in ("grounded", "role_signals", "role_data", "scene_turns", "scene_data",
                         "command_language", "live_commands"):
                for suffix in (".gd", ".gd.uid"):
                    name = store.PREFIX + stem + suffix
                    self.assertEqual(archive.read(name), (ROOT / "godot" / name).read_bytes())
            svg = archive.read(store.PREFIX + "icon.svg")
            self.assertEqual(svg, (ROOT / "docs/brand/gamecue.svg").read_bytes())
            self.assertEqual(ElementTree.fromstring(svg).tag, "{http://www.w3.org/2000/svg}svg")

    def test_reproducible_and_exclusive(self):
        second = store.build(self.work / "another.zip")
        self.assertEqual(self.artifact.read_bytes(), second.read_bytes())
        with self.assertRaises(FileExistsError):
            store.build(second)

    def test_missing_or_extra_content_fails(self):
        with zipfile.ZipFile(self.artifact, "a") as archive:
            archive.writestr("addons/gamecue_ai/tests/stowaway.gd", "extends Node")
        with self.assertRaises(ValueError):
            store.verify(self.artifact)
        with zipfile.ZipFile(self.work / "missing.zip", "w") as archive:
            archive.writestr("addons/gamecue_ai/plugin.cfg", "[plugin]")
        with self.assertRaises(ValueError):
            store.verify(self.work / "missing.zip")
        with patch.object(store, "ROOT", self.work):
            with self.assertRaises(FileNotFoundError):
                store.build(self.work / "invalid.zip")
        self.assertFalse((self.work / "invalid.zip").exists())

    def test_blank_install(self):
        if not ENGINE:
            self.skipTest("Use --engine PATH for a real blank-project replay.")
        project = self.work / "game"
        store.verify(self.artifact)
        with zipfile.ZipFile(self.artifact) as archive:
            archive.extractall(project)
        config = project / "project.godot"
        config.write_text(PROJECT, encoding="utf8")
        env = os.environ.copy()
        for key in ("APPDATA", "LOCALAPPDATA", "HOME", "TEMP", "TMP", "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
            env[key] = str(self.work)
        env["GAMECUE_FIRST_CAPTURE"] = ""

        def run(*flags):
            process = subprocess.run([ENGINE, "--path", project, *flags], env=env, cwd=project, timeout=65,
                                     capture_output=True, encoding="utf8", errors="replace",
                                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            output = process.stdout + process.stderr
            if process.returncode or "ERROR:" in output or "FAIL:" in output:
                self.fail(output[-2300:])
            return output

        run("--headless", "--editor", "--quit")
        self.assertEqual(1, config.read_text("utf8").count('GameCueAI="*res://addons/gamecue_ai/client.gd"'))
        run("--headless", "--quit-after", "5", SCENE)
        (project / "probe.gd").write_text(DRIVER, encoding="utf8")
        flags = ["--headless"]
        if CAPTURES:
            CAPTURES.mkdir(parents=True, exist_ok=True)
            env["GAMECUE_FIRST_CAPTURE"] = str(CAPTURES)
            flags = ["--windowed", "--position", "16000,16000", "--resolution", "1280x720",
                     "--rendering-method", "gl_compatibility", "--audio-driver", "Dummy"]
        output = run(*flags, "--quit-after", "360", "--script", "res://probe.gd")
        self.assertRegex(output, r"GAMECUE_STORE checks=[1-9]\d+ failures=0")
        print(next(line for line in output.splitlines() if "GAMECUE_STORE " in line))
        if CAPTURES:
            images = [(CAPTURES / f"first-{lang}.png").read_bytes() for lang in ("en", "zh")]
            for image in images:
                self.assertTrue(image.startswith(b"\x89PNG\r\n\x1a\n") and len(image) > 20000)
            self.assertNotEqual(*images)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--screenshots", type=Path, help="Optional graphical replay output directory")
    args, rest = parser.parse_known_args()
    if args.screenshots and not args.engine:
        parser.error("--screenshots requires --engine")
    ENGINE = args.engine.resolve(strict=True) if args.engine else None
    CAPTURES = args.screenshots.resolve() if args.screenshots else None
    unittest.main(argv=[sys.argv[0], *rest])
