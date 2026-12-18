"""Audit the two archived reference-advice probes. Never loads weights or contacts a service."""
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
KIT = "3a347ddf55ebf8f95329a0f6ea4242d7fbc498a902e1090444ccbebf37131b3f"
PINS = {
    "offline": "3d60eb3539109d2e29d9d5b2e47e7f765d4f6bd2d66af995bd25c6106a4ed9d6",
    "local": "da0ca2917c6289934b753a0dbdc3508c4c76b209cabff26a006814e468ba29b5",
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def main():
    names = ("ReferenceAdvice.cs", "Checks.cs", "reference_advice.gd", "checks.gd", "check.py")
    sources = {name: sha256((HERE / name).read_bytes()).hexdigest() for name in names}
    for mode, pin in PINS.items():
        data = (HERE / "records13" / (mode + ".json")).read_bytes()
        require(sha256(data).hexdigest() == pin, mode + " record changed")
        record = json.loads(data)
        require(record["format"] == "gamecue.advice.v1" and record["sdk"] == KIT and
                record["sources"] == sources and record["cloud"] is False and
                record["playMode"] is False and record["localModel"] is (mode == "local"),
                mode + " identity")
        hosts = record["hosts"]
        require(set(hosts) == {"dotnet", "godot", "unity"}, "host coverage")
        for host, items in hosts.items():
            if mode == "offline":
                require(items == ("REFERENCE_ADVICE_OK" if host == "godot"
                                   else "REFERENCE_ADVICE_CS13_OK"), host + " harness")
                continue
            require([row["expected"] for row in items] == [-1, -1, -1, 0, 1, -1, -1], host)
            require([row["cancel"] for row in items] == [False] * 6 + [True], host)
            second = "preview" if host == "godot" else "clarify"
            require([row["kind"] for row in items] ==
                    ["abstain"] * 3 + ["preview", second, "clarify", "cancelled"], host)
            for row in items:
                require(row["suggested"] == (row["expected"] if row["kind"] == "preview" else -1),
                        host + " incorrect highlight")
            print(host, "requests in ms", [row["latency_ms"] for row in items[3:6]])


if __name__ == "__main__":
    main()
