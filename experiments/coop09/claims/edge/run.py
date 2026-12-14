"""Replay adversarial room lifecycles in two hosts without a provider or a running editor."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


class Tape:
    def __init__(self):
        self.events = []
        self.checks = []
        self.cases = set()

    def emit(self, *args, result=1, held=None, guards=0, writes=0, nested="-", now=None, closed=0):
        if held is not None:
            self.held = held
        if now is not None:
            self.now = now
        self.events.append(" ".join(map(str, args)))
        expected = (result, self.held, guards, writes, nested, self.now, closed)
        self.checks.append((self.case, " ".join(map(str, expected))))

    def world(self, epoch=1, ttl=300):
        self.emit("world", epoch, result="ok", held=0, now=0)
        self.emit("register", 1, "lei", ttl)
        self.emit("register", 2, "ami", 300)
        self.emit("publish", 1, 1, 0)

    def start(self, name, ttl=300):
        if name in self.cases:
            raise ValueError(f"Duplicate case {name}")
        self.case = name
        self.cases.add(name)
        self.world(ttl=ttl)

    def look(self, actor, frame, tick, generation=1, revision=1, distance=1, scan="single", held=None):
        self.emit("look", actor, frame, tick, generation, revision, distance, scan, held=held)

    def preview(self, actor=1, key=1, tick=0, **changes):
        self.look(actor, key, tick, **changes)
        self.emit("ask", actor, key, key, "index", result="preview")

    def award(self, actor=1, ticket=1, frame=1, tick=0, ttl=8):
        self.emit("offer", actor, ticket, frame, 1, ttl, now=tick)
        self.emit("resolve", tick, held=1)

    def confirm(self, actor, ticket, tick, **changes):
        self.look(actor, 12, tick, **changes)
        self.emit("confirm", actor, ticket, 12, "ok", guards=1, now=tick)

    def settle(self, actor, ticket, tick, held=0, **changes):
        self.look(actor, 13, tick, **changes)
        self.emit("settle", actor, ticket, 13, "ok", held=held, guards=1, writes=1, now=tick)

    def validate(self, engine, rows):
        if len(rows) != len(self.events):
            raise ValueError(f"{engine} emitted {len(rows)} rows for {len(self.events)} operations")
        for i, (row, (case, expected)) in enumerate(zip(rows, self.checks)):
            if row != expected:
                raise ValueError(f"{engine} {case} row {i+1}: {self.events[i]}\n"
                                 f"result held guards writes nested tick closed\n"
                                 f"actual   {row}\nexpected {expected}")


def preemption(tape):
    # A stale high-priority preview must not deny a newly sighted peer its only turn.
    for reason, changes in (
        ("generation", {"generation": 2}),
        ("scene", {"revision": 2}),
        ("motion", {"distance": 6}),
        ("deadline", {}),
    ):
        tape.start("preemption/" + reason, ttl=4)
        tape.preview()
        tick = 4 if reason == "deadline" else 1
        tape.emit("publish", changes.get("generation", 1), 1, tick, now=tick)
        tape.look(1, 3, tick, **changes)
        tape.preview(2, 2, tick, **changes)
        tape.emit("offer", 1, 1, 3, 3, 8, result=0)
        tape.award(2, 2, 2, tick)
        tape.confirm(2, 2, tick + 1, **changes)
        tape.settle(2, 2, tick + 2, **changes)

    tape.start("preemption/equivalent_resample", ttl=4)
    tape.preview()
    tape.look(1, 3, 1)
    tape.award(frame=3, tick=1)
    tape.confirm(1, 1, 2)
    tape.settle(1, 1, 3)

    for ttl in (0, 3601):
        tape.start(f"preemption/invalid_ttl_{ttl}", ttl=4)
        tape.preview()
        tape.emit("offer", 1, 1, 1, 3, ttl, result=0)
        tape.emit("resolve", 0, result=0)

    # Test both the direct preview and a locally simulated, later review answer.
    for reviewed in (False, True):
        tape.start("preemption/expiry_" + ("review" if reviewed else "direct"), ttl=4)
        tape.preview()
        if reviewed:
            tape.emit("begin", 1, 1, 1, 1)
            tape.look(1, 2, 1)
            tape.emit("finish", 1, 1, 2, 2, result="preview")
        key = 2 if reviewed else 1
        tape.award(ticket=key, frame=key, tick=int(reviewed), ttl=100)
        tape.confirm(1, key, 2)
        tape.emit("advance", 3, now=3)
        tape.emit("advance", 4, held=0, now=4)
        tape.preview(2, 3, 4)
        tape.award(2, 3, 3, 4)
        tape.confirm(2, 3, 5)
        tape.settle(2, 3, 6)


def resampling(tape):
    for tick, stage in enumerate(("queued", "awarded", "running")):
        for reason, changes in (
            ("revision", {"revision": 2}),
            ("generation", {"generation": 2}),
            ("motion", {"distance": 7}),
            ("occlusion", {"scan": "covered"}),
            ("extra_item", {"scan": "ordered"}),
        ):
            tape.start(f"resample/{stage}/{reason}")
            tape.preview()
            tape.emit("offer", 1, 1, 1, 3, 8)
            if stage != "queued":
                tape.emit("resolve", 0, held=1)
            if stage == "running":
                tape.confirm(1, 1, 1)
            tape.preview(2, 2, tick)
            tape.emit("offer", 2, 2, 2, 1, 8, now=tick)
            tape.look(1, 3, tick, held=0, **changes)
            tape.emit("current", 1, result="none")
            tape.emit("resolve", tick, held=1)
            tape.emit("current", 2, result="preview")
            tape.emit("settle", 1, 1, 3, "ok", result=0)
            tape.confirm(2, 2, tick + 1)
            tape.settle(2, 2, tick + 2)

    # Object identity and eligibility are independent of sensor enumeration order.
    tape.start("resample/equivalent_reordering")
    tape.preview(scan="ordered")
    tape.look(1, 2, 0, scan="reversed")
    tape.emit("offer", 1, 1, 2, 3, 8)
    tape.look(1, 3, 0, scan="ordered")
    tape.emit("resolve", 0, held=1)
    tape.confirm(1, 1, 1, scan="reversed")
    tape.settle(1, 1, 2, scan="ordered")


def malformed(tape):
    # Perception can represent a 64-bit generation that the claim board cannot.
    # Reject it before a future timestamp erases another actor's valid pending bid.
    tape.start("input/oversized_generation")
    tape.preview(2, 2)
    tape.emit("offer", 2, 2, 2, 1, 8)
    tape.preview(generation=2**31, tick=1)
    tape.emit("offer", 1, 1, 1, 3, 8, result=0)
    tape.emit("resolve", 0, held=1)
    tape.confirm(2, 2, 1)
    tape.settle(2, 2, 2)

    tape.start("input/invalid_frame")
    tape.preview()
    tape.emit("bad_frame", 1, 1, result=0)
    tape.award()
    tape.confirm(1, 1, 1)
    tape.settle(1, 1, 2)

    # A fresh malformed batch consumes the old view. A foreign or late packet cannot.
    for fault in ("scope", "stale", "invalid_live"):
        tape.start("input/" + fault)
        tape.preview()
        tape.award()
        tape.confirm(1, 1, 1)
        invalid = fault == "invalid_live"
        tape.emit("reject", 1, 2, fault, result=fault, held=0 if invalid else 1)
        tape.emit("current", 1, result="none" if invalid else "running")
        if invalid:
            tape.emit("settle", 1, 1, 12, "ok", result=0)
        else:
            tape.settle(1, 1, 2)


def slots(tape):
    for stage in ("queued", "awarded", "running"):
        for change in ("close", "swap"):
            tape.start(f"slots/{stage}/{change}")
            tape.emit("publish", 1, 1, 0, "other")
            tape.preview()
            tape.preview(2, 2, 0, scan="other")
            tape.emit("offer", 1, 1, 1, 1, 8)
            tape.emit("offer", 2, 2, 2, 1, 8)
            if stage != "queued":
                tape.emit("resolve", 0, result=2, held=2)
            if stage == "running":
                tape.confirm(1, 1, 1)
            tick = int(stage == "running")
            tape.emit("publish", 1 if change == "close" else 2, int(change == "swap"), tick,
                      held=0 if stage == "queued" else 1)
            tape.emit("current", 1, result="none")
            tape.emit("current", 2, result="preview")
            if stage == "queued":
                tape.emit("resolve", 0, held=1)
            tape.confirm(2, 2, tick + 1, scan="other")
            tape.settle(2, 2, tick + 2, scan="other")

    tape.start("slots/independent_writes")
    tape.emit("publish", 1, 1, 0, "other")
    tape.preview()
    tape.preview(2, 2, 0, scan="other")
    tape.emit("offer", 1, 1, 1, 1, 8)
    tape.emit("offer", 2, 2, 2, 1, 8)
    tape.emit("resolve", 0, result=2, held=2)
    tape.confirm(1, 1, 1)
    tape.confirm(2, 2, 1, scan="other")
    tape.settle(1, 1, 2, held=1)
    tape.settle(2, 2, 2, scan="other")

    tape.start("slots/republication")
    tape.emit("publish", 2, 1, 0)
    tape.preview(generation=2)
    tape.award(ttl=3)
    tape.emit("publish", 1, 0, 0, result=0)
    tape.emit("publish", 2, 1, 1, now=1)
    tape.confirm(1, 1, 2, generation=2)
    tape.emit("publish", 2, 1, 3, now=3, held=0)
    tape.emit("current", 1, result="none")


def callbacks(tape):
    for transition in ("confirm", "settle"):
        for action in ("close", "swap", "expire", "stop", "leave", "dispose", "resample",
                       "deny", "invalid_reason", "null_reason"):
            tape.start(f"guard/{transition}/{action}")
            tape.preview()
            tape.award()
            if transition == "settle":
                tape.confirm(1, 1, 1)
            tape.look(1, 2, 2)
            tape.emit(transition, 1, 1, 2, action, result=0, held=0, guards=1,
                      nested=1 if action in ("close", "swap", "expire", "leave") else "-",
                      now=12 if action == "expire" else 2, closed=int(action == "dispose"))
            tape.emit(transition, 1, 1, 2, "ok", result=0, closed=int(action == "dispose"))
            if action in ("close", "swap"):
                tape.emit("publish", 1, 1, 2, result=0)
            if action == "leave":
                tape.emit("detached", 1)
                tape.emit("register", 1, "guest", 300)
                tape.preview(1, 3, 3)
                tape.award(1, 3, 3, 3)
                tape.confirm(1, 3, 4)
                tape.settle(1, 3, 5)

    for action in ("recursive", "stop_effect", "dispose_effect", "unknown"):
        tape.start("effect/" + action)
        tape.preview()
        tape.award()
        tape.confirm(1, 1, 1)
        tape.look(1, 2, 2)
        disposed = int(action == "dispose_effect")
        tape.emit("settle", 1, 1, 2, action, result=int(action == "recursive"),
                  held=0, guards=1, writes=1, nested=0 if action == "recursive" else "-",
                  now=2, closed=disposed)
        tape.emit("settle", 1, 1, 2, "ok", result=0, closed=disposed)
        tape.emit("publish", 1, 1, 2, result=0, closed=disposed)
        if not disposed:
            tape.emit("publish", 2, 1, 2)


def turnover(tape):
    for stage in ("queued", "awarded", "running"):
        for name in ("lei", "guest"):
            tape.start(f"seat/{stage}/{name}")
            tape.emit("channel", 1)
            tape.emit("remember", 1, 1)
            tape.preview()
            tape.emit("offer", 1, 1, 1, 1, 8)
            if stage != "queued":
                tape.emit("resolve", 0, held=1)
            if stage == "running":
                tape.confirm(1, 1, 1)
            tape.emit("unregister", 1, held=0)
            tape.emit("unregister", 1, result=0)
            tape.emit("detached", 1)
            tape.emit("register", 1, "ami", 300, result=0)
            tape.emit("register", 1, name, 300)
            tick = 0 if stage == "queued" else 2
            tape.preview(1, 2, tick)
            tape.emit("late_ask", 1, 1, result="none")
            tape.emit("late_ask", 1, 2, result="none")
            tape.emit("offer", 1, 1, 2, 3, 8, result=0)
            tape.emit("offer", 1, 2, 1, 3, 8, result=0)
            tape.award(1, 2, 2, tick)
            tape.emit("late_sample", 1)
            tape.emit("confirm", 1, 1, 2, "ok", result=0)
            tape.confirm(1, 2, tick + 1)
            tape.emit("settle", 1, 1, 12, "ok", result=0)
            tape.settle(1, 2, tick + 2)

    tape.start("seat/exchange")
    tape.preview(1, 1, 0)
    tape.preview(2, 2, 0)
    tape.emit("unregister", 1)
    tape.emit("unregister", 2)
    tape.emit("register", 2, "lei", 300)
    tape.emit("register", 1, "ami", 300)
    tape.preview(2, 3, 1)
    for receipt in (1, 2):
        tape.emit("offer", 2, receipt, 3, 3, 8, result=0)
        tape.emit("offer", 2, 3, receipt, 3, 8, result=0)
    tape.award(2, 3, 3, 1)
    tape.confirm(2, 3, 2)
    tape.settle(2, 3, 3)

    tape.start("seat/review")
    tape.preview()
    tape.emit("begin", 1, 1, 1, 1)
    tape.emit("unregister", 1)
    tape.emit("register", 1, "lei", 300)
    tape.preview(1, 2, 1)
    tape.emit("finish", 1, 1, 2, 3, result="none")
    tape.emit("current", 1, result="preview")
    tape.award(1, 2, 2, 1)
    tape.confirm(1, 2, 2)
    tape.settle(1, 2, 3)

    for epoch in (1, 2):
        tape.start(f"reload/epoch_{epoch}")
        tape.emit("remember", 1, 1)
        tape.preview()
        tape.award()
        tape.confirm(1, 1, 1)
        tape.emit("dispose", held=0, closed=1)
        tape.emit("settle", 1, 1, 12, "ok", result=0, closed=1)
        tape.world(epoch)
        tape.preview(1, 2, 0)
        tape.emit("late_ask", 1, 2, result="none")
        tape.emit("offer", 1, 1, 2, 3, 8, result=0)
        tape.emit("offer", 1, 2, 1, 3, 8, result=0)
        tape.award(1, 2, 2, 0)
        tape.confirm(1, 2, 1)
        tape.emit("settle", 1, 1, 12, "ok", result=0)
        tape.settle(1, 2, 2)

    for stop in ("interrupt", "ask"):
        tape.start("cancellation/" + stop)
        tape.preview()
        tape.award()
        tape.confirm(1, 1, 1)
        if stop == "ask":
            tape.look(1, 2, 2)
            tape.emit("ask", 1, 2, 2, "stop", result="cancel", held=0)
        else:
            tape.emit("interrupt", 1, result="ok", held=0)
        tape.emit("settle", 1, 1, 12, "ok", result=0)
        tape.preview(2, 3, 2)
        tape.award(2, 3, 3, 2)
        tape.confirm(2, 3, 3)
        tape.settle(2, 3, 4)


def run(command, cwd, marker=None):
    result = subprocess.run(command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            timeout=120, env={**os.environ, "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
                                            "DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE": "1"})
    text = result.stdout.decode("utf8", "replace")
    if result.returncode or "ERROR:" in text or (marker and marker not in text.splitlines()):
        raise RuntimeError(f"{command[0]} failed\n{text[-2800:]}")


def dotnet(work, events):
    # Keep even the SDK project's bin/obj out of the working tree.
    sources = [HERE / "Edge.csproj", HERE / "Probe.cs", HERE.parent / "ClaimRoom.cs",
               HERE.parent / "ClaimBoard.cs", ROOT / "src/LSM.GameAI/LSM.GameAI.csproj"]
    for src in sources:
        dest = work / src.relative_to(ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
    runtime = Path("packages/com.lsm.gameai/Runtime")
    shutil.copytree(ROOT / runtime, work / runtime, ignore=shutil.ignore_patterns("*.meta"))
    project = work / HERE.relative_to(ROOT)
    run(["dotnet", "restore", "Edge.csproj", "--configfile", ROOT / "NuGet.Config"], project)
    run(["dotnet", "build", "Edge.csproj", "-c", "Release", "--no-restore",
         "--disable-build-servers"], project)
    output = work / "dotnet.txt"
    run(["dotnet", "bin/Release/net10.0/Edge.dll", events, output], project, "CLAIM_EDGE_OK")
    return output.read_text("ascii").splitlines()


def godot(engine, work, events):
    project = work / "consumer"
    claims = project / "claims"
    addons = project / "addons/gamecue_ai"
    claims.mkdir(parents=True)
    addons.mkdir(parents=True)
    for filename in ("claim_room.gd", "claim_board.gd"):
        shutil.copyfile(HERE.parent / filename, claims / filename)
    for src in (ROOT / "godot/addons/gamecue_ai").glob("*.gd"):
        shutil.copyfile(src, addons / src.name)
    shutil.copyfile(HERE / "probe.gd", project / "probe.gd")
    (project / "project.godot").write_bytes(b'config_version=5\n[application]\nconfig/name="Claim edges"\n')
    output = work / "godot.txt"
    run([engine, "--headless", "--path", project, "--log-file", work / "godot.log",
         "--script", "res://probe.gd", "--", events, output], project, "CLAIM_EDGE_OK")
    return output.read_text("ascii").splitlines()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    hosts = parser.add_mutually_exclusive_group(required=True)
    hosts.add_argument("--engine", type=Path, help="Godot 4.8 console executable for a paired run")
    hosts.add_argument("--dotnet-only", action="store_true", help="Run only the C# host")
    options = parser.parse_args()
    engine = options.engine.resolve(strict=True) if options.engine else None
    tape = Tape()
    preemption(tape)
    resampling(tape)
    malformed(tape)
    slots(tape)
    callbacks(tape)
    turnover(tape)
    cache = ROOT / ".artifacts/review-coop09"
    cache.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=cache) as folder:
        work = Path(folder).resolve()
        events = work / "events.txt"
        events.write_bytes(("\n".join(tape.events) + "\n").encode("ascii"))
        managed = dotnet(work, events)
        tape.validate(".NET", managed)
        if engine:
            native = godot(engine, work, events)
            tape.validate("Godot", native)
            if managed != native:
                raise ValueError("Host traces differ")
        digest = sha256(("\n".join(managed) + "\n").encode("ascii")).hexdigest()
        label = ".NET + Godot" if engine else ".NET only"
        print(f"PASS {len(tape.cases)} cases, {len(managed)} operations, {label}, {digest}")


if __name__ == "__main__":
    main()
