"""Verify published Windows evidence and optionally hash downloaded packages without launching them."""
import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "results/2026-12-14-windows08"
PLAYERS = "12ee66b2e8935195ab2f740916238f01310319d8a087b5679e7e872095124859"
FITTED = "5d5bb8e65a92549b21c1f5b97e2538fabd58fd039e4648f1494ff9a772036caf"


def check(value, detail):
    if not value:
        raise ValueError(detail)


def read(name, digest):
    data = (DATA / name).read_bytes()
    check(sha256(data).hexdigest() == digest, "Changed recording " + name)
    return json.loads(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, help="Optional directory with all five downloaded ZIPs")
    args = parser.parse_args()
    first = read("players.json", PLAYERS)
    other = read("specialists.json", FITTED)
    players, full = first["players"], other["archives"]
    check(first["commit"] == other["commit"] == other["intent_reference"]["commit"], "Different builds")
    check(first["source_unchanged"] and first["source_file_count"] == 277, "Input snapshot")
    check(set(players) == {"Intent", "Review", "Review-8T"} and set(full) == {"Full", "Fitted-Kit"},
          "Edition inventory")
    tests = commands = errors = 0
    for tier, result in players.items():
        check(result["cache_tests"] == ["first", "repeat", "repair"], "Cache cases")
        check(result["threads"] == result["manifest"]["threads"] == (8 if tier == "Review-8T" else 4),
              "Thread settings")
        scenes = result["checks"]
        check(set(scenes) == {"standard", "experimental", "scoped", "grounded", "scene"}, "Scene inventory")
        count = 0
        for mode, row in scenes.items():
            check(row["bilingual_room_passes"] == 2, "Missing language")
            if mode in {"scene", "grounded"}:
                check(row["old_click_blocked"] == row["running_cancelled"] == row["confirmed"] == 2, mode)
            count += row["mounted_pack_assertions"]
            commands += row["commands"]["passed"]
            errors += row["commands"]["wrongActions"]
        for key in ("rain_shelter", "loopback"):
            check(result[key]["failures"] == 0, key)
            count += result[key]["checks"]
        check(count == result["mounted_pack_assertions"] == 847, "Per-edition count")
        tests += count
    check(tests == first["mounted_pack_assertions"] == 2541 and commands == 240 and errors == 0, "Totals")
    reference = other["intent_reference"]
    check(reference["archive_sha256"] == players["Intent"]["sha256"] and
          reference["matched_runtime_count"] == first["shared_compiled_scripts_and_data"] == 92, "Runtime parity")
    check(len(other["mode_checks"]) == 6 and all(row["ok"] for row in other["mode_checks"].values()), "Modes")
    check(other["rain_shelter_host"]["direct_external_script"] == "no test output"
          and other["rain_shelter_host"]["full"] == "--main-pack GameCueAI.exe", "Host evidence")
    for key in ("kit", "packed"):
        check(other["rain_shelter"][key] == players["Intent"]["rain_shelter"], "Shelter " + key)
    print("Recorded Windows checks:", tests, "command cases:", commands, "wrong actions:", errors)
    print("Full and Kit shelter checks match Intent. Full's external script did not report. "
          "The separate --main-pack probe passed. No games launched.")
    if args.archives is None:
        return
    for tier, result in {**players, **full}.items():
        name = f"GameCueAI-Windows-{tier}-0.8.0.zip"
        check(result.get("zip", result.get("file")) == name, "Unexpected filename")
        path = args.archives / name
        check(path.is_file() and not path.is_symlink() and path.stat().st_size == result["bytes"], "Size " + name)
        with path.open("rb") as stream:
            check(file_digest(stream, "sha256").hexdigest() == result["sha256"], "Hash " + name)
        print("Matched", name)


if __name__ == "__main__":
    main()
