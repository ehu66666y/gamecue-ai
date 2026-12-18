"""Recount the archived CPU trials from the raw responses without starting a model."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOSTS = {"dotnet", "godot", "unity"}
PINS = {
    "records14/pilot.json": "48a38c75c0f8f809b75f5b0c9c26111f134067f72d6c472b325d94e666fc3455",
    "records14/profiles.json": "b29a830de27e4694250863a360614f59a49eb026851443c896e1a50e2c9302f5",
    "HabitProbe.cs": "469e5eb75e3300e636611b86cc2a4d57d05e9a9c5a46ea5a3aabb8ed0bd2b714",
    "habit_probe.gd": "c3306ce139b6dcc5755fc2e47f2922fbd5a4c07e91a472d1eda4652b9527abab",
    "check_gate.py": "0b8881eb13c811c142bf56ad9f0c9d4cededa4129309749cdf7638be0ed4e6d5",
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def audit(profiles):
    require(set(profiles) == HOSTS, "incomplete host list")
    shared = None
    times = []
    for host, profile in profiles.items():
        probes = profile["probes"]
        require(len(probes) == 7 and profile["loadMs"] > 0, host + " sample size")
        route = []
        for index, row in enumerate(probes):
            offer = "touch_cuff" if index == 3 else "raise_finger"
            outcome = row["outcome"]
            require(row["offered"] == offer and 0 < row["readyMs"] < 5500, host + " request")
            require(outcome in (("interrupted",) if index == 6 else (offer, "none")), host + " reply")
            peak = row["peak1e4"]
            require((0 < peak <= 10000) if outcome == offer else peak == 0, host + " sample")
            route.append((outcome, peak))
            if index < 6:
                times.append(row["readyMs"])
        require(shared is None or shared == route, "recorded host mismatch")
        shared = route
    print("Sampled weights x 10,000", shared, "ready ms", min(times), max(times))
    return [name for name, _ in shared]


def main():
    for path, pin in PINS.items():
        require(sha256((HERE / path).read_bytes()).hexdigest() == pin, path)
    records = [json.loads((HERE / "records14" / name).read_bytes())
               for name in ("pilot.json", "profiles.json")]
    for record in records:
        require(record["format"] == "gamecue.gesture-probe.v1" and record["cases"] == 265
                and set(record["parity"]) == HOSTS and record["simulatedReceipt"]
                and not (record["cloud"] or record["playMode"] or record["framesRendered"]),
                "scope changed")
        for key in ("kit", "output", "worker", "manifest"):
            require(record[key] == records[0][key], key)
    pilot, comparison = [r["live"] for r in records]
    require(set(comparison) == {"bare", "habit"}, "missing comparison")
    # These are historical observations. A new run need not choose the same gestures.
    require(audit(pilot) == audit(comparison["bare"]) == ["none"] * 6 + ["interrupted"], "control")
    require(audit(comparison["habit"]) == ["none", "none", "raise_finger", "touch_cuff", "none",
                                           "raise_finger", "interrupted"], "recorded choices")


if __name__ == "__main__":
    main()
