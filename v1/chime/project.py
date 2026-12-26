"""Stage a standalone edition without touching the source developer kit."""
from __future__ import annotations

import json
from pathlib import Path
import runpy
import shutil

HERE = Path(__file__).resolve().parent


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Incompatible Third Chime source at " + old[:70])
    return text.replace(old, new)


def section(text, first, after, replacement):
    start = text.index(first)
    stop = text.index(after, start)
    return text[:start] + replacement + text[stop:]


def stage(dev: Path, project: Path, template: Path, version: str, story: bool):
    # The caller has authenticated this exact generator and every input it uses.
    runpy.run_path(str(dev / "performance/sample/build.py"))["build"](dev, project, "godot")
    samples = project / "samples"
    slot_path = samples / "chime_slot.gd"
    slot = slot_path.read_text("utf-8")
    slot = once(slot, 'var _profile := ""', '''var review_enabled := bool(ProjectSettings.get_setting("chime/reviewer", false))
var _profile := ""''')
    slot = section(slot, "\tfor arg in OS.get_cmdline_user_args():", "\treturn GesturePerformance.new(",
                   "\tsettings.local_only = not review_enabled\n")
    slot = once(slot, "\tsettings.local_only = true\n", "")
    slot_path.write_text(slot, "utf-8", newline="\n")

    scene_path = samples / "chime.gd"
    scene = scene_path.read_text("utf-8")
    scene = once(scene, "var live_story := false", """var has_reviewer := bool(ProjectSettings.get_setting("chime/reviewer", false))
var live_story := has_reviewer""")
    scene = section(scene, "\tfor arg in OS.get_cmdline_user_args():", "\n\nfunc _exit_tree()",
                    """\tif has_reviewer and not worker.start("", SEAL):
\t\tprovider_error = "platform"
\tif OS.get_cmdline_user_args().has("--check-chime"):
\t\tadd_child(preload("chime_probe.gd").new())


func _switch_mode() -> void:
\tif not has_reviewer:
\t\treturn
\t# A mode change ends the line. Hand off confirmed history only.
\t_cut()
\tvar snapshot := cues.capture(_now, checkpoint)
\tslot.review_enabled = not live_story
\tvar replacement := slot.new_actor()
\tif snapshot.is_empty() or not replacement.restore(snapshot, _now, checkpoint):
\t\tslot.review_enabled = live_story
\t\tnotice = "failed"
\t\treturn
\tcues = replacement
\tlive_story = slot.review_enabled
\tphase = "idle"
\tnotice = ""
\tpeak = 0.0
\taccepted = ""
""")
    scene = once(scene, 'KEY_H:"hand"', 'KEY_F2:"mode", KEY_H:"hand"')
    scene = once(scene, "\t\tprovider_error = worker.error\n", """\t\tprovider_error = worker.error
\t\tvar location := OS.get_executable_path()
\t\tif provider_error in ["assets", "load"] and location.to_utf8_buffer().size() != location.length():
\t\t\tprovider_error = "path"
""")
    scene = once(scene, '\t\t"hand":', '''\t\t"mode":
\t\t\t_switch_mode()
\t\t"hand":
\t\t\tnotice = ""''')
    scene_path.write_text(scene, "utf-8", newline="\n")

    ledger_path = samples / "chime_ledger.gd"
    ledger = ledger_path.read_text("utf-8")
    ledger = once(ledger, 'const NEXT :=', 'const HAND := Rect2(998, 738, 405, 38)\nconst NEXT :=')
    ledger = once(ledger, 'static func target(point: Vector2) -> String:\n',
                  '''static func target(point: Vector2) -> String:
\tif HAND.has_point(point):
\t\treturn "hand"
\tif TAB.has_point(point) and ProjectSettings.get_setting("chime/reviewer", false):
\t\treturn "mode"
''')
    ledger = once(ledger, "\t_speech()\n", """\t_speech()
\tif scene.has_reviewer:
\t\tvar hot := hover == "mode"
\t\tdraw_rect(TAB, Color(TEAL if hot else NIGHT))
\t\tdraw_rect(TAB, Color(BRASS), false, 1.5, true)
\t\t_text(780, 32, 35, "F2", 19, BRASS, 2, HORIZONTAL_ALIGNMENT_CENTER)
\t\tpen(819, 21, 819, 43, BRASS, 1)
\t\tvar label := (_word(["Use habits", "切到本地习惯"]) if scene.live_story
\t\t\telse _word(["Ask CPU", "启用剧情审核"]))
\t\t_text(825, 32, 116, label, 16, PAPER, 0, HORIZONTAL_ALIGNMENT_CENTER)
""")
    ledger = once(ledger, 'if scene.provider_error != "":', 'if scene.live_story and scene.provider_error != "":')
    ledger = once(ledger, 'label = _word(["Unavailable", "不可用"]) + " · " + scene.provider_error',
                  '''label = _word(["Unavailable", "不可用"]) + " · " + scene.provider_error
\t\tif scene.provider_error == "path":
\t\t\tlabel = _word(["Check install path", "加载失败 · 请检查路径"])''')
    ledger = once(ledger, '["H · free the hand", "H · 松开右手"]',
                  '["H  ·  Hand occupied. Release", "H  ·  右手占用中，点此松开"]')
    ledger = once(ledger, '["H · occupy the hand", "H · 占用右手"]',
                  '["H  ·  Occupy the right hand", "H  ·  点此占用右手"]')
    ledger = once(ledger, '''\tif scene.notice in NOTICES:
\t\tnote = _word(NOTICES[scene.notice])''', '''\tif hover == "hand":
\t\tdraw_rect(HAND, Color("e2cb9b"))
\telif scene.notice in NOTICES:
\t\tnote = _word(NOTICES[scene.notice])
\telif scene.live_story and scene.provider_error == "path":
\t\tnote = _word(["Try an ASCII folder or press F2 for habits", "换到英文路径，或按 F2 使用本地习惯"])''')
    ledger_path.write_text(ledger, "utf-8", newline="\n")
    page_path = samples / "lantern_page.gd"
    page = once(page_path.read_text("utf-8"), '"Clear live", "清本轮"', '"Reset", "清本轮"')
    page_path.write_text(page, "utf-8", newline="\n")

    shutil.copyfile(HERE / "chime_probe.gd", samples / "chime_probe.gd")
    shutil.copyfile(HERE / "seal.svg", project / "seal.svg")
    edition = "Story" if story else "Local"
    file_version = version.split("-")[0] + ".0"
    (project / "project.godot").write_text(f"""config_version=5
[application]
config/name="The Third Chime · 第三声铃 · GameCue AI {version}"
config/version="{version}"
config/use_custom_user_dir=true
config/custom_user_dir_name="GameCueAI/ThirdChime-v1/{edition}"
config/icon="res://seal.svg"
run/main_scene="res://samples/chime.tscn"
run/max_fps=60
boot_splash/show_image=false
boot_splash/bg_color=Color(0.13, 0.098, 0.133, 1)

[chime]
reviewer={str(story).lower()}

[display]
window/size/viewport_width=1440
window/size/viewport_height=810
window/size/window_width_override=1152
window/size/window_height_override=648

[rendering]
renderer/rendering_method="gl_compatibility"
renderer/rendering_method.mobile="gl_compatibility"
textures/canvas_textures/default_texture_filter=1
""", encoding="utf-8", newline="\n")
    (project / "export_presets.cfg").write_text(f"""[preset.0]
name="Third Chime"
platform="Windows Desktop"
runnable=true
dedicated_server=false
custom_features=""
export_filter="all_resources"
include_filter="*.gch"
exclude_filter=""
export_path=""
script_export_mode=2

[preset.0.options]
custom_template/debug=""
custom_template/release={json.dumps(template.as_posix(), ensure_ascii=False)}
debug/export_console_wrapper=0
binary_format/embed_pck=true
binary_format/architecture="x86_64"
codesign/enable=false
application/modify_resources=true
application/icon="res://seal.svg"
application/file_version="{file_version}"
application/product_version="{file_version}"
application/company_name="LSM"
application/product_name="The Third Chime"
application/file_description="GameCue AI {version} · {edition}"
application/copyright="Copyright 2026 LSM"
application/export_angle=0
application/export_d3d12=0
application/export_d3d12_agility_sdk=0
""", encoding="utf-8", newline="\n")
