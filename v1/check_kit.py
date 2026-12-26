"""Check the clean 1.0 developer kit with Python's standard library and optional .NET."""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build

ROLES = frozenset(("gamecue-field", "gamecue-models", "gamecue-acting"))
BINARY_PAIRS = (
    ("CSharp/Resources/GameCueLab.bytes", "Godot/addons/gamecue_reader/speech.bin"),
    ("CSharp/Resources/GameCueRainLane.png", "Godot/samples/rain_lane.png"),
)
ALLOWED_BINARY = {"DevKit/" + p for pair in BINARY_PAIRS for p in pair}
ALLOWED_BINARY.update({"habits/example.gch", "habits/studio/studio.gch"})


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def skill(name, text):
    """Deliberately limited to the two one-line YAML fields shipped in these three roles."""
    fields, mark, body = text.partition("\n---\n")
    require(mark and fields.startswith("---\n") and body.strip(), name + " has no body or metadata")
    result = {}
    for field in fields.splitlines()[1:]:
        key, delimiter, value = field.partition(": ")
        require(delimiter and key in ("name", "description") and key not in result,
                "Unexpected or duplicate skill metadata in " + name)
        if value.startswith('"'):
            value = json.loads(value)
        else:
            require(value[:1].isalpha() and ": " not in value and " #" not in value,
                    "Use a JSON-quoted description in " + name)
        require(isinstance(value, str) and value == value.strip() and value.isprintable(),
                "Non-portable metadata in " + name)
        result[key] = value
    require(result.get("name") == name and len(name) <= 64 and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name),
            "Skill name must match its directory")
    description = result.get("description", "")
    require(0 < len(description) <= 1024 and not re.search(r"[<>]", description),
            "Bad skill description in " + name)


def references(files, name, text):
    count = 0
    for raw in re.findall(r"\]\(([^)]+)\)", text):
        target = urlsplit(raw)
        if target.scheme == "https" and target.netloc:
            continue
        require(not (target.netloc or target.scheme), "Unexpected document URL in " + name)
        if not target.path:
            continue
        path = unquote(target.path)
        require(not path.startswith("/") and "\\" not in path, "Use relative links in " + name)
        parent = list(PurePosixPath(name).parent.parts)
        for part in PurePosixPath(path).parts:
            if part == "..":
                require(parent, "Reference outside Developer in " + name)
                parent.pop()
            else:
                parent.append(part)
        # Compare against the exact ledger spelling, including on Windows.
        destination = "/".join(parent)
        require(destination in files or any(entry.startswith(destination + "/") for entry in files),
                f"Broken link in {name} to {raw}")
        count += 1
    return count


def audit(files):
    roles, links, scripts, opaque = set(), 0, 0, set()
    require(len({k.casefold() for k in files}) == len(files), "Case collision")
    require(build.ledger({k: v for k, v in files.items() if k != build.LEDGER}) == files[build.LEDGER],
            "Developer file hashes do not match")
    for left, right in BINARY_PAIRS:
        require(files["DevKit/" + left] == files["DevKit/" + right], "Inconsistent engine resource " + right)
    for key, data in files.items():
        if key in ALLOWED_BINARY:
            opaque.add(key)
            continue
        text = data.decode("utf-8-sig")
        require("\0" not in text and not key.casefold().endswith(
            (".dll", ".exe", ".gguf", ".pt", ".safetensors", ".pfx", ".pem")),
            "Unexpected binary or private file " + key)
        if key.endswith(".py"):
            compile(data, key, "exec")
            scripts += 1
        if key.endswith(".md"):
            links += references(files, key, text)
        if key.startswith("skills/") and key.endswith("/SKILL.md"):
            role = PurePosixPath(key).parent.name
            require(key == f"skills/{role}/SKILL.md", "Nested skill " + key)
            skill(role, text)
            roles.add(role)
    require(roles == ROLES, "Missing or unrecognized integration skills")
    require(opaque == ALLOWED_BINARY, "Unexpected set of embedded resources")
    return {"files": len(files), "links": links, "scripts": scripts, "resources": len(opaque),
            "roles": sorted(roles), "ledgerSHA256": build.digest(files[build.LEDGER])}


def runtime(folder, dotnet):
    def run(name, *args, expect=0):
        cmd = [sys.executable, "-I", "-B", "-S", "-X", "utf8", str(folder / name), *map(str, args)]
        child = subprocess.run(cmd, cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, timeout=240)
        if child.returncode != expect:
            raise RuntimeError(f"{name} exited {child.returncode}\n" +
                               (child.stdout + child.stderr).decode("utf8", errors="replace")[-2300:])
        return child.stdout.decode("utf-8-sig").strip()
    plan = json.loads(run("swap.py", "--json", expect=1))
    require(plan["error"] == "empty_inbox" and plan["status"] == "blocked" and plan["operation"] == "plan"
            and plan["readOnly"] and not plan["network"] and not plan["activeChanged"]
            and not (folder / "Builds").exists(), "An empty inbox must leave state untouched")
    print("Read-only model plan and empty inbox verified")
    if not dotnet:
        return
    with tempfile.TemporaryDirectory(prefix="gamecue-v1-") as test:
        print(run("sessions/check.py", "--host", "dotnet"))
        print(run("performance/check.py", "--dotnet", dotnet, "--scratch", test))
        run("performance/delivery/check.py")
        print("Offline performance profiles and cache invalidation checked")
        print(run("performance/accent/check.py", "--dotnet", dotnet, "--scratch", test))
        for probe in ("check_adapt12", "check_swap_plan"):
            print(run("checks/" + probe + ".py", "--scratch", test))
            print(probe, "passed")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--developer", type=Path, required=True, help="Clean portable directory from v1/build.py")
    p.add_argument("--dotnet", action="store_true", help="Include .NET 10 and model planner checks")
    args = p.parse_args()
    root = args.developer.resolve(strict=True)
    files = build.assemble(root / build.GD / "speech.bin")
    build.verify(files, root)
    print(json.dumps(audit(files), sort_keys=True))
    dotnet = shutil.which("dotnet") if args.dotnet else None
    require(not args.dotnet or dotnet, "Missing .NET SDK")
    runtime(root, dotnet)
    build.verify(files, root)


if __name__ == "__main__":
    main()
