"""Audit the archived reference-advice probes. Never loads weights or contacts a service."""
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
KIT13 = "3a347ddf55ebf8f95329a0f6ea4242d7fbc498a902e1090444ccbebf37131b3f"
PINS13 = {
    "offline": "3d60eb3539109d2e29d9d5b2e47e7f765d4f6bd2d66af995bd25c6106a4ed9d6",
    "local": "da0ca2917c6289934b753a0dbdc3508c4c76b209cabff26a006814e468ba29b5",
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


KIT14 = "49ebb64d035de72cdf499f24acc9171f0864a77858f308a3605e5c280dcc9a8e"
PINS14 = {
    "offline": "b6a2cf2e33f7ebe4aca3e9bd0bf4a1b3dd521f22e87a201b9b5ffc9585ebff3f",
    "local": "7ccd8b9c2722bdc1cf7e58e8391383a94875b007ba6ce1a9a66fb9c0fae91280",
}


def audit(directory, kit, pins, marker, sources):
    for mode, pin in pins.items():
        data = (HERE / directory / (mode + ".json")).read_bytes()
        require(sha256(data).hexdigest() == pin, mode + " record changed")
        record = json.loads(data)
        require(record["format"] == "gamecue.advice.v1" and record["sdk"] == kit and
                record["sources"] == sources and record["cloud"] is False and
                record["playMode"] is False and record["localModel"] is (mode == "local"),
                mode + " identity")
        hosts = record["hosts"]
        require(set(hosts) == {"dotnet", "godot", "unity"}, "host coverage")
        for host, items in hosts.items():
            if mode == "offline":
                require(items == ("REFERENCE_ADVICE_OK" if host == "godot"
                                   else marker), host + " harness")
                continue
            require([row["expected"] for row in items] == [-1, -1, -1, 0, 1, -1, -1], host)
            require([row["cancel"] for row in items] == [False] * 6 + [True], host)
            second = "preview" if host == "godot" else "clarify"
            require([row["kind"] for row in items] ==
                    ["abstain"] * 3 + ["preview", second, "clarify", "cancelled"], host)
            for row in items:
                require(row["suggested"] == (row["expected"] if row["kind"] == "preview" else -1),
                        host + " incorrect highlight")
            print(directory, host, "requests in ms", [row["latency_ms"] for row in items[3:6]])


def main():
    # Preview 13 sources are historical. Both entire raw records remain pinned.
    pilot = json.loads((HERE / "records13/offline.json").read_bytes())["sources"]
    audit("records13", KIT13, PINS13, "REFERENCE_ADVICE_CS13_OK", pilot)
    runtime = HERE.parent / "Developer/advice"
    paths = (runtime / "ReferenceAdvice.cs", runtime / "reference_advice.gd", HERE / "Checks.cs",
             HERE / "checks.gd", HERE / "check.py")
    sources = {path.name: sha256(path.read_bytes()).hexdigest() for path in paths}
    audit("records14", KIT14, PINS14, "REFERENCE_ADVICE_CS_OK", sources)


if __name__ == "__main__":
    main()
