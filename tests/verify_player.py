"""Exercise an exported Windows game in an isolated, disposable user profile."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


def check_review(exe, user):
    log = user / "review.log"
    env = {**os.environ, "APPDATA": str(user), "LOCALAPPDATA": str(user)}
    proc = subprocess.run([exe, "--headless", "--log-file", log, "--", "--check-cabin", "--with-encoder", "--with-reader"],
                          cwd=exe.parent, env=env, timeout=90, capture_output=True,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    data = log.read_text("utf-8") if log.exists() else proc.stderr.decode("utf-8", "replace")
    if proc.returncode or "ERROR:" in data or "GAMECUE_REVIEW true" not in data or "GAMECUE_HOUSE " not in data:
        raise RuntimeError(data[-2600:])
    print("PASS Rain House, interruptions, search and local decoder review")


def launch(exe, user, attempt):
    log = user / (attempt + ".log")
    env = {**os.environ, "APPDATA": str(user), "LOCALAPPDATA": str(user)}
    proc = subprocess.run([exe, "--headless", "--log-file", log, "--", "--verify-bundle"],
                          cwd=exe.parent, env=env, timeout=120, capture_output=True,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    data = log.read_text("utf-8") if log.exists() else proc.stderr.decode("utf-8", "replace")
    if proc.returncode or "ERROR:" in data or "GAMECUE_BUNDLE " not in data:
        raise RuntimeError(data[-2600:])
    report = json.loads(data.split("GAMECUE_BUNDLE ", 1)[1].splitlines()[0])
    print(attempt, report["startupMs"], "ms", report["status"],
          [(report[group][0]["tier"], report[group][0]["text"]) for group in ("answers", "english")])
    return report


def check(report, tier, files):
    status = report["status"]
    if status["tier"] != tier or status.get("files", {}) != files:
        raise RuntimeError(f"Expected {tier} with {files}, got {status}")
    routes = [None] * 4 if tier == "offline" else ["time", "fare", "inn", None]
    if report["routes"] != routes:
        raise RuntimeError("Unexpected semantic matches: " + str(report["routes"]))
    items = [[], [], [], ["ticket"], []] if tier == "offline" else [
        ["umbrella"], ["lamp"], ["ticket"], ["ticket"], []]
    actions = ["stop"] * 3 if tier == "offline" else ["walk", "run", "stop"]
    if [r["matches"] for r in report["search"]] != items:
        raise RuntimeError("Unexpected bag results: " + str(report["search"]))
    if [r["action"] for r in report["control"]] != actions:
        raise RuntimeError("Unexpected directions: " + str(report["control"]))
    for result, total, halted in zip(report["checks"], (10, 6), (5, 3), strict=True):
        if (not result.get("ok") or result["passed"] != total or result["halted"] != halted
                or result["wrongActions"] or (tier == "offline") != (result["modelHits"] == 0)):
            raise RuntimeError("Command regression: " + str(result))
    if tier != "offline" and any(r["tier"] != "intent" for r in report["control"] + report["search"][:4]):
        raise RuntimeError("Expected an actual embedding result.")
    play = ["menu", "settings", None, None] if tier == "offline" else ["quests", "captions", "missing", "letter"]
    if report["play"] != play or report["media"] != ["postcard.dusk", "loop.dusk"]:
        raise RuntimeError("Gameplay routes or authored media changed.")
    for group in ("answers", "english"):
        auto, match, fallback = report[group]
        if auto["tier"] != tier or not auto["text"].strip():
            raise RuntimeError("Unexpected automatic reply: " + str(auto))
        if tier != "offline" and (match["tier"] != "intent" or match["routeId"] != "fare"):
            raise RuntimeError("Expected a reviewed answer about the fare: " + str(match))
        if fallback["tier"] != "offline" or fallback["source"] != "fallback":
            raise RuntimeError("The offline ceiling was bypassed.")
        if tier == "offline" and (match["tier"] != "offline" or auto["text"] != fallback["text"]):
            raise RuntimeError("Offline deployment used a provider.")


def verify(player, tier, storage):
    exe = player.resolve(strict=True)
    roles = {"generate": ["intent", "generate"], "intent": ["intent"], "offline": []}[tier]
    if bool(list(exe.parent.rglob("*.gguf"))) != (bool(roles) and storage == "sidecar"):
        raise RuntimeError("Unexpected distribution layout.")
    first = "extracted" if storage == "packed" else "sidecar"
    second = "cached" if storage == "packed" else "sidecar"
    with tempfile.TemporaryDirectory(prefix="GameCue-player-") as tmp:
        user = Path(tmp).resolve()
        check(launch(exe, user, "first"), tier, dict.fromkeys(roles, first))
        check(launch(exe, user, "repeat"), tier, dict.fromkeys(roles, second))
        caches = list(user.rglob("*.gguf"))
        if len(caches) != (len(roles) if storage == "packed" else 0):
            raise RuntimeError("Unexpected cache contents in isolated APPDATA.")
        if caches:
            manifest = json.loads((exe.parent / "Licenses/model-manifest.json").read_text("utf-8"))
            digest = manifest["intent"]["sha256"]
            probe = next(p for p in caches if p.stem == digest)
            if not probe.resolve(strict=True).is_relative_to(user) or probe.is_symlink():
                raise RuntimeError("Refusing to modify a file outside the test cache.")
            with probe.open("r+b") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                    raise RuntimeError("Cache does not match manifest.")
                stream.seek(0)
                stream.write(b"TEST")
            expected = dict.fromkeys(roles, "cached")
            expected["intent"] = "extracted"
            check(launch(exe, user, "repair"), tier, expected)
            with probe.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                    raise RuntimeError("Cache repair did not restore original bytes.")
        if tier == "generate":
            check_review(exe, user)
    print("PASS", exe.name, tier, storage)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--player", type=Path, required=True)
    parser.add_argument("--tier", choices=("generate", "intent", "offline"), default="generate")
    parser.add_argument("--storage", choices=("packed", "sidecar"), default="packed")
    verify(**vars(parser.parse_args()))
