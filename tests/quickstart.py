"""Run the exact quickstart snippet in two fresh Godot projects."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CHECK = """extends SceneTree

func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var client := root.get_node("GameCueAI")
	var until := Time.get_ticks_msec() + 30000
	while client.bundle_status.state == "warming" and Time.get_ticks_msec() < until:
		await process_frame
	var trained := "--fitted" in OS.get_cmdline_user_args()
	if trained != client.has_specialists():
		quit(4)
		return
	for english in [true, false]:
		var instance := load("res://label.gd").new() as Label
		instance.set("english", english)
		root.add_child(instance)
		for i in 8:
			await process_frame
		var cue: Dictionary = client.get_cue("ferry.ask")
		var expected: String = cue.fallback
		if trained:
			for route in cue.routes:
				if route.id == "fare":
					expected = route.text
		if instance.text != expected:
			printerr("Unexpected answer ", instance.text)
			quit(5)
			return
		instance.queue_free()
		await process_frame
	print("PASS quickstart ", trained)
	quit(0)
"""


def verify(engine, kit):
    snippet = (ROOT / "docs/GODOT-QUICKSTART.md").read_text("utf-8").split("```gdscript\n")[1].split("\n```")[0]
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        for fitted in [False, True] if kit else [False]:
            project = folder / ("trained" if fitted else "authored")
            if fitted:
                shutil.copytree(kit, project)
            else:
                shutil.copytree(ROOT / "godot/addons", project / "addons", ignore=shutil.ignore_patterns("native"))
            (project / "data").mkdir()
            for name in ("ferry.json", "ferry.en.json"):
                shutil.copyfile(ROOT / "godot/data" / name, project / "data" / name)
            config = project / "project.godot"
            config.write_text('config_version=5\n[application]\nconfig/name="GameCueIntro"\n'
                              '[editor_plugins]\nenabled=PackedStringArray("res://addons/gamecue_ai/plugin.cfg")\n',
                              encoding="utf-8")

            def run(*args):
                process = subprocess.run([engine, "--headless", "--path", project, *args], cwd=project,
                                         env={**os.environ, "APPDATA": temporary, "LOCALAPPDATA": temporary},
                                         text=True, encoding="utf-8", errors="replace", capture_output=True,
                                         timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                if process.returncode or "ERROR:" in process.stdout + process.stderr:
                    raise RuntimeError((process.stdout + process.stderr)[-800:])
                return process.stdout

            run("--editor", "--quit")
            (project / "label.gd").write_text(snippet, encoding="utf-8")
            (project / "verify.gd").write_text(CHECK, encoding="utf-8")
            result = run("--script", "res://verify.gd", "--", "--fitted" if fitted else "--authored")
            if "PASS quickstart" not in result:
                raise RuntimeError(result[-400:])
            print(result.strip().splitlines()[-1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--kit", type=Path)
    args = parser.parse_args()
    verify(args.engine.resolve(strict=True), args.kit)
