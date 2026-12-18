"""Rehearse only on previously disclosed material. Never launches a story model."""
import argparse
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
import queue
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blind
import prepare as prep
from train import TRANSFER, digest, encode, save, teach
from teach import require


def reject(callback):
    try:
        callback()
    except (ValueError, FileExistsError):
        return
    raise AssertionError("Unexpectedly accepted a changed input")


def gates(folder, cues, keys):
    reject(lambda: prep.validate(cues))  # Public scenes cannot be used for first encounters.
    names = {beat: f"sample_{i:02d}" for i, beat in enumerate(sorted({c["beat"] for c in cues}))}
    fixture = [dict(c, scene=f"fixture_{i//12}", beat=names[c["beat"]]) for i, c in enumerate(cues)]
    prep.validate(fixture)
    for index, changes in [(0, dict(intent="still")), (1, dict(played=[])),
                           (0, dict(beat=cues[0]["beat"])), (1, dict(tone="changed")),
                           (4, dict(beat="thank_the_cloud_ferryman")), (4, dict(scene="wrong")),
                           (4, dict(id=fixture[0]["id"])), (4, dict(choices=["small_nod", "index_raise"])),
                           (4, dict(played=["none"])), (4, dict(traits=["world", "key"]))]:
        broken = deepcopy(fixture)
        broken[index].update(changes)
        reject(lambda: prep.validate(broken))
    (folder / "open").mkdir()
    (folder / "sealed").mkdir()
    text, labels = encode(fixture), encode(keys)
    commitments = {prep.INPUT: digest(text), prep.KEY: digest(labels)}
    save(folder / "commitments.json", encode(commitments))
    save(folder / prep.INPUT, text)
    require(prep.study(folder) == (fixture, commitments, None), "Commitment check")
    save(folder / prep.KEY, labels)
    reject(lambda: prep.study(folder))
    require(prep.study(folder, True)[2] == keys, "Key alignment")
    (folder / prep.KEY).write_bytes(labels + b" ")
    reject(lambda: prep.study(folder, True))


def rehearsal(args, folder, cues, keys):
    disclosed = teach.rows(TRANSFER / "predictions.json")
    scores, wires = prep.replay(cues)
    old = {(i, arm, order): wire for i, arm, order, wire, *_ in disclosed["calls"] if arm == "canonical"}
    require(len(old) == 120 and all(wires[k] == wire for k, wire in old.items()), "Canonical replay")
    system = disclosed["system"]
    traces = prep.attest(scores, wires, system)
    if args.kit:
        require(prep.hosts(args, cues) == (system, traces), "Three-host mismatch")
    sent = []

    @contextmanager
    def fake():
        def ask(serial, instruction, wire):
            require(serial == len(sent)+1 and instruction == system, "Mock request")
            sent.append(wire)
            if serial == 1:
                raise queue.Empty
            if serial == 2:
                raise OSError
            if serial == 3:
                raise ValueError
            return '{"choice":1}' if serial % 3 else '{"choice":0}'
        yield ask

    path = folder / "simulation.json"
    meta = blind.header("fixture", {}, system, traces, rehearsal=True)
    blind.record(path, cues, meta, fake)
    reject(lambda: blind.record(path, cues, meta, fake))
    require(sent == [wire for wire in wires.values() if wire], "Number or content of actual attempts")
    prediction = teach.rows(path)
    reject(lambda: blind.decode(cues, prediction, "fixture", {}))  # Never valid production evidence.
    choices, times = blind.decode(cues, prediction, "fixture", {}, rehearsal=True)
    report = blind.summarize(cues, keys, choices, times)
    require(report["workerAttempts"] == 166 and report["workerSkips"] == 74, "Slot accounting")
    a = report["arms"]
    require(a["studio"]["forward"]["match"] == 42 and not a["studio"]["changed"], "Studio regression")
    require(len(a["veto"]["forward"]["pairs"]) == 10, "History pairs")
    require(a["canonical"]["workerAttemptTime"]["n"] == 120 and
            a["canonical"]["workerReplyTime"]["n"] == 118 and a["veto"]["workerAttempts"] == 46 and
            a["veto"]["workerReplyTime"]["n"] == 45, "Retries, skips or timeouts in latency")
    require(blind.latency([], "ms", 10**6) is None, "Empty timing sample")
    skip = next(i for i, row in enumerate(prediction["slots"]) if row[3] is None)
    for group, index, column, value in [
            ("local", 0, 3, {"unknown": 1}), ("local", 0, 4, True), ("slots", skip, 6, 1),
            ("slots", skip, 5, '{"choice":0}'), ("slots", 0, 3, 2), ("slots", 0, 4, "{}"),
            ("slots", 0, 5, '{"choice":3}'), ("slots", 0, 2, 1)]:
        tampered = deepcopy(prediction)
        tampered[group][index][column] = value
        reject(lambda: blind.decode(cues, tampered, "fixture", {}, rehearsal=True))
    prediction["slots"].pop()
    reject(lambda: blind.decode(cues, prediction, "fixture", {}, rehearsal=True))
    print("Disclosed-only rehearsal passed. Simulated worker, 166 attempts, 74 skips, 3 failures.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for flag in ("scratch", "kit", "dotnet", "editor", "engine"):
        cli.add_argument("--" + flag, type=Path, required=flag == "scratch")
    args = cli.parse_args()
    if args.kit and not (args.dotnet and args.editor and args.engine):
        cli.error("Supply all three engines with --kit")
    args.scratch.mkdir(parents=True, exist_ok=True)
    cues, keys = [teach.rows(TRANSFER / path) for path in (prep.INPUT, prep.KEY)]
    with TemporaryDirectory(dir=args.scratch) as temp:
        root = Path(temp)
        gates(root, cues, keys)
        rehearsal(args, root, cues, keys)


if __name__ == "__main__":
    main()
