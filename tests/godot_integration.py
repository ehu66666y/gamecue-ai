"""Run a real Godot 4 project against isolated local fixtures. No model or engine downloads."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading

from integration import ROOT, Fixture, ThreadingHTTPServer, bridge, free_port, HOST, FLAGS


def verify(engine, project):
    token = secrets.token_hex(24)
    env = {**os.environ, "GAMEAI_TOKEN": token}
    # Scene tests exercise user:// saves. Keep them separate from installed games.
    home = project.parent / "home"
    home.mkdir()
    for key in ("APPDATA", "LOCALAPPDATA", "HOME", "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
        env[key] = str(home)

    def run(*args, marker="GAMECUE_GODOT"):
        proc = subprocess.run([engine, "--headless", "--path", project, *args], encoding="utf-8",
                              errors="replace", stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              timeout=35, env=env, creationflags=FLAGS)
        lines = proc.stdout.splitlines()
        if (proc.returncode or "ERROR:" in proc.stdout or "FAIL:" in proc.stdout
                or (marker and marker not in proc.stdout)):
            raise RuntimeError("\n".join(lines[-24:]))
        if marker:
            line = next(text for text in lines if marker in text)
            print(line[:95])
            return line

    # Simulate adding the plugin to a new game. Do this only in the disposable copy.
    config = project / "project.godot"
    entry_line = 'GameCueAI="*res://addons/gamecue_ai/client.gd"'
    config.write_text(config.read_text("utf-8").replace(entry_line, ""), encoding="utf-8")
    run("--editor", "--quit", marker="")
    if config.read_text("utf-8").count(entry_line) != 1:
        raise RuntimeError("The addon must register its autoload in a fresh project.")
    run("--quit-after", "5", marker="")
    run("--", "--check-cabin", marker='GAMECUE_HOUSE {"languages":2,"model":[],"ok":true}')
    grounded = run("--", "--check-cabin", "--grounded-turns", marker="GAMECUE_GROUNDED ")
    if '"ok":true' not in grounded or '"running_cancelled":2' not in grounded or '"old_click_blocked":2' not in grounded:
        raise RuntimeError("Grounded cabin confirmation failed: " + grounded)
    scene = run("--", "--check-cabin", "--scene-turns", marker="GAMECUE_SCENE ")
    if '"ok":true' not in scene or '"running_cancelled":2' not in scene or '"old_click_blocked":2' not in scene:
        raise RuntimeError("Scene cabin confirmation failed: " + scene)
    for flags in ((), ("--", "--scene-turns", "--grounded-turns", "--scoped-turns", "--experimental-turns")):
        panel = run("--script", "res://tests/scene_ui.gd", *flags, marker="GAMECUE_SCENE_UI ")
        if not re.search(r"checks=[1-9]\d* failures=0\b", panel):
            raise RuntimeError("Scene UI checks failed: " + panel)
    alignment = run("--script", "res://tests/observation_alignment.gd", marker="GAMECUE_OBSERVATION_ALIGNMENT ")
    if not re.search(r"checks=[1-9]\d* failures=0\b", alignment):
        raise RuntimeError("Observation alignment failed: " + alignment)
    for name, marker in (("coordination", "GAMECUE_COORDINATION checks="),
                         ("catalog", "CATALOG_OK checks="), ("perception", "PERCEPTION_OK ")):
        result = run("--script", f"res://tests/{name}.gd", marker=marker)
        if not re.search(re.escape(marker) + r"[1-9]\d* failures=0\b", result):
            raise RuntimeError(f"{name} failed: {result}")
    # Simulate the full sequence at 60 physics ticks per second without
    # sleeping through the memory-expiry and interruption windows.
    shelter = run("--fixed-fps", "60", "--script", "res://tests/lookout.gd",
                  "--quit-after", "5800", marker="GAMECUE_LOOKOUT ")
    report = json.loads(shelter.split("GAMECUE_LOOKOUT ", 1)[1])
    if not report["checks"] or report["failures"]:
        raise RuntimeError("Rain Shelter failed: " + shelter)
    reader = run("--script", "res://tests/command_reader.gd", marker="GAMECUE_COMMAND_READER ")
    if "failures=0" not in reader:
        raise RuntimeError("Literal command reader checks failed")
    commands = run("--script", "res://tests/live_commands.gd", marker="GAMECUE_LIVE_COMMANDS ")
    if not re.search(r"checks=[1-9]\d* failures=0\b", commands):
        raise RuntimeError("Live command checks failed: " + commands)
    for language in ("--zh", "--en"):
        sample = run("--script", "res://tests/first_scene_ui.gd", "--", language, marker="GAMECUE_FIRST_SCENE_UI ")
        if not re.search(r"checks=[1-9]\d* failures=0\b", sample):
            raise RuntimeError("First scene input checks failed: " + sample)
    from scene_intent import write_vectors
    vectors = home / "safety.tsv"
    count = write_vectors(vectors)
    env["GAMECUE_SCENE_VECTORS"] = str(vectors)
    safety = run("--script", "res://tests/scene_guard.gd", marker=f"GAMECUE_SCENE_GUARD rows={count} ")
    if "failures=0" not in safety:
        raise RuntimeError("Scene reference checks failed")
    del env["GAMECUE_SCENE_VECTORS"]
    run("--script", "res://tests/companions.gd", marker="GAMECUE_COMPANIONS ")
    run("--script", "res://tests/session.gd", marker="GAMECUE_SESSION ")
    run("--script", "res://tests/adaptive.gd", "--", "--trace-export", marker="GAMECUE_ADAPTIVE_TEST ")
    session_counts = []
    for flags in ((), ("--", "--responsive"), ("--", "--scoped")):
        result = run("--script", "res://tests/refined_session.gd", *flags, marker="GAMECUE_REFINED_SESSION ")
        match = re.search(r"GAMECUE_REFINED_SESSION checks=([1-9]\d*) failures=0\s*$", result)
        if not match:
            raise RuntimeError("Missing or failed session checks: " + result)
        session_counts.append(int(match.group(1)))
    for policy, count in zip(("Responsive", "Scoped"), session_counts[1:], strict=True):
        if count < session_counts[0]:
            raise RuntimeError(policy + " session ran fewer checks than the baseline.")
    guard = run("--script", "res://tests/scope_guard.gd", marker="GAMECUE_SCOPE_GUARD ")
    if not re.search(r"GAMECUE_SCOPE_GUARD checks=[1-9]\d* failures=0\s*$", guard):
        raise RuntimeError("Missing or failed scope guard checks: " + guard)
    for test, tag in (("grounded_guard", "GROUNDED_GUARD"), ("interruption", "INTERRUPTION")):
        report = run("--script", f"res://tests/{test}.gd", marker=f"GAMECUE_{tag} ")
        if not re.search(r"checks=[1-9]\d* failures=0\b", report):
            raise RuntimeError("Missing grounded coverage: " + report)
    run("--script", "res://tests/studio.gd", marker="GAMECUE_STUDIO ")
    run("--script", "res://tests/nav_approach_3d.gd", marker="GAMECUE_NAV ")
    run("--script", "res://tests/behavior.gd", "--", "--validation", marker="GAMECUE_BEHAVIOR ")
    env["GAMECUE_CABIN_CASES"] = str(ROOT / "benchmarks/cabin-inputs.json")
    run("--script", "res://tests/interactions.gd", marker="GAMECUE_CABIN ")
    entry = ["--script", "res://tests/check.gd"]
    run(*entry)
    edge = ["--script", "res://tests/edge.gd"]
    run(*edge)
    with bridge(token=token) as port:
        run(*entry, "--", str(port), "offline", "offline")
    run(*entry, "--", str(free_port()), "offline", "unavailable")

    with ThreadingHTTPServer((HOST, 0), Fixture) as server:
        server.mode = "ok"
        server.calls = []
        server.reply = "船随潮走。"
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            upstream = str(server.server_port)
            with bridge("--tier", "generate", "--upstream-port", upstream,
                        "--embed-port", upstream, token=token) as port:
                run(*entry, "--", str(port), "generate")
                server.reply = "<think>test</think>"
                run(*entry, "--", str(port), "intent")
            if [p for p, _ in server.calls] != ["/v1/chat/completions", "/v1/embeddings"] * 2:
                raise RuntimeError("The engine sent extra requests or used the wrong backend.")
            server.calls.clear()
            server.reply = "media.ready"
            with bridge("--tier", "intent", "--embed-port", upstream, token=token) as port:
                run(*edge, "--", str(port), "intent")
            with bridge("--embed-port", upstream, "--embed-model", "local", "--media-port", upstream, token=token) as port:
                run(*edge, "--", str(port), "media")
            if [p for p, _ in server.calls] != ["/v1/embeddings"] * 4 + ["/v1/media/generate"] * 2:
                raise RuntimeError("Unexpected search, control or media calls.")
        finally:
            server.shutdown()
            worker.join(timeout=2)
    # Each standalone test constructs its own project, bindings and fixture data.
    for script, extra, limit in (("benchmarks/crowd.py", ["--test"], 90), ("tests/cuepack.py", [], 150)):
        # Windows CREATE_NO_WINDOW can otherwise hide the child test report.
        child = subprocess.run([sys.executable, script, "--engine", engine, *extra], cwd=ROOT,
                               timeout=limit, creationflags=FLAGS, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, encoding="utf8", errors="replace")
        if child.returncode:
            raise RuntimeError(f"{script} failed\n{child.stdout[-3000:]}")
        print(child.stdout.strip())
    print("Godot project, standalone scene tests and authenticated bridge passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--project", type=Path, default=ROOT / "godot")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        game = Path(folder) / "project"
        shutil.copytree(args.project, game, ignore=shutil.ignore_patterns(".godot"))
        examples = game.parent / "examples/behavior"
        examples.mkdir(parents=True)
        for name in ("events.csv", "phrases.csv"):
            shutil.copyfile(ROOT / "examples/behavior" / name, examples / name)
        verify(args.engine.resolve(strict=True), game)
