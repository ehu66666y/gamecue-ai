"""Verify both launches, including the slow first launch. The task key stays local."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / (name + ".json")).read_bytes())


def verify():
    runs = [load(n) for n in ("first","later")]
    digest = hashlib.sha256((ROOT / "inputs.json").read_bytes()).hexdigest()
    for run in runs:
        if run["public"] != digest or run["protocol"] != "gamecue.field.v1":
            raise ValueError("Input checksum")
        if set(run["traces"]) != {"dotnet","godot","unity"}:
            raise ValueError("Missing host")
    if runs[0]["kit"] != runs[1]["kit"]:
        raise ValueError("Changed kit")
    signature = None
    times = {}
    for host in ("dotnet","godot","unity"):
        times[host] = []
        for run in runs:
            record = run["traces"][host]
            samples = record["rows"]
            if len(samples)!=32 or record["warmTicks"] or record["frequency"]<=0:
                raise ValueError("Expected a cold start with 32 inputs")
            current = [{k:v for k,v in r.items() if k!="ticks"} for r in samples]
            if signature is not None and signature!=current:
                raise ValueError("Different decisions")
            signature=current
            ordered = sorted(r["ticks"] for r in samples)
            if ordered[0]<0:
                raise ValueError("Negative duration")
            times[host].append(round(1_000_000*ordered[(95*len(samples)-1)//100] / record["frequency"], 2))
    return times


if __name__ == "__main__":
    print("First and later P95, microseconds", verify())
