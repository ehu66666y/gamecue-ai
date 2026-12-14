"""Audit archived Windows test counts. Optionally match the three v0.7.0 downloads."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "results/2026-12-14-windows-07/summary.json"
SEAL = "07e30b22aec3576af3a3728b2afc7f33d384fb20f6f1fd9cdf34f2c81d2fb4ad"


def verify(path, digest, size):
    if not path.is_file() or path.is_symlink() or (size is not None and path.stat().st_size != size):
        raise ValueError("Missing or wrong size: " + path.name)
    with path.open("rb") as reader:
        if file_digest(reader, "sha256").hexdigest() != digest:
            raise ValueError("Wrong digest: " + path.name)


def check(downloads):
    verify(SOURCE, SEAL, None)
    record = json.loads(SOURCE.read_bytes())
    total = 0
    for tier in ("Intent", "Review", "Review-8T"):
        player = record["players"][tier]
        if downloads:
            verify(downloads / f"GameCueAI-Windows-{tier}-0.7.0.zip", player["sha256"], player["bytes"])
        if player["cache_tests"] != ["first", "repeat", "repair"]:
            raise ValueError("Missing model cache check")
        count = 0
        for mode in ("standard", "experimental", "scoped", "grounded", "scene"):
            row = player["checks"][mode]
            if row["bilingual_room_passes"] != 2 or row["commands"] != {"passed": 16, "wrongActions": 0, "halted": 8}:
                raise ValueError(f"Unexpected controls: {tier} {mode}")
            if mode in ("grounded", "scene"):
                if any(row[k] != 2 for k in ("old_click_blocked", "running_cancelled", "confirmed")):
                    raise ValueError(f"Unexpected receipt: {tier} {mode}")
            elif row["decoder_review"] != (tier != "Intent"):
                raise ValueError("Incorrect review tier")
            count += row["mounted_pack_assertions"]
        if count != player["mounted_pack_assertions"]:
            raise ValueError("Inconsistent mounted checks")
        total += count
    if total != record["mounted_pack_assertions"]:
        raise ValueError("Wrong total")
    print(f"{total} recorded pack checks verified. " +
          ("Three archive digests match." if downloads else "No release downloads inspected."))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", required=True, action="store_true")
    parser.add_argument("--downloads", type=Path, help="Optional directory containing the three v0.7.0 player ZIPs")
    check(parser.parse_args().downloads)
