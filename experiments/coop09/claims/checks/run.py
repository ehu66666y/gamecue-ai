"""Exercise a portable host-only claim board, with a test oracle independent of its state machine."""
import argparse
import hashlib
import itertools
import os
from pathlib import Path
import random
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
LIMIT = 2**31 - 1


class Tape:
    def __init__(self):
        self.lines = []
        self.checks = []
        self.group = "setup"

    def add(self, op, *args, want=None, held=None, epoch=None, tick=None):
        self.lines.append(" ".join(map(str, (op, *args))))
        self.checks.append((self.group, want, epoch, tick, held))

    def validate(self, label, lines):
        if len(lines) != len(self.lines):
            raise ValueError(f"{label} {len(lines)} rows, expected {len(self.lines)}")
        for i, (expected, row) in enumerate(zip(self.checks, lines)):
            columns = row.split()
            if len(columns) != 4 or any(v is not None and str(v) != actual
                                        for v, actual in zip(expected[1:], columns)):
                raise ValueError(f"{label} row {i+1} ({expected[0]}) {self.lines[i]} got {row}, expected {expected[1:]}")


def lifecycle(tape):
    do = tape.add
    tape.group = "authority and atomic one-shot spend"
    do("new", 77, 4, 2, want="ok", epoch=77, tick=0, held=0)
    do("offer", 77, 1, 1, 1, 1, 2, 0, 3, want="unavailable")
    do("publish", 77, 1, 1, 1, 0, want=1)
    do("offer", 77, 1, 1, 1, 1, 2, 0, 3, want="stale")
    do("offer", 77, 1, 2, 1, 1, 2, 0, 3, want="queued")
    do("get", 1, 77, 1, 2, 0, want=0)
    do("resolve", 77, 0, want=1, held=1)
    do("resolve", 77, 0, want=-1, held=1)
    do("get", 1, 77, 1, 2, 0, want=1)
    do("get", 2, 77, 2, 2, 0, want=0)
    do("offer", 77, 2, 1, 1, 1, 3, 0, 5, want="closed")
    for attempt in [(2,1,2,1,1,0), (1,2,2,1,1,0), (1,1,1,1,1,0), (1,1,2,2,1,0), (1,1,2,1,2,0)]:
        do("spend", *attempt, want=0, held=1)
    do("matches", 1, 1, 2, 1, 1, 1, want=1)
    do("offer", 77, 2, 2, 1, 1, 3, 1, 9, want="queued")
    do("resolve", 77, 1, want=0, held=1)
    do("get", 2, 77, 2, 2, 1, want=0)
    do("spend", 1, 1, 2, 1, 1, 1, want=1, held=0)
    do("spend", 1, 1, 2, 1, 1, 1, want=0)
    do("publish", 77, 1, 1, 1, 1, want=0)
    do("offer", 77, 2, 3, 1, 1, 3, 2, 5, want="unavailable")
    do("publish", 77, 1, 2, 1, 2, want=1)
    do("publish", 77, 1, 1, 0, 2, want=0)
    do("offer", 77, 1, 3, 1, 2, 0, 2, 2, want="queued")
    do("resolve", 77, 2, want=1)
    do("get", 2, 77, 1, 3, 2, want=1)
    do("matches", 1, 1, 3, 1, 2, 2, want=0)
    do("withdraw", 77, 1, 2, want=0, held=1)
    do("publish", 77, 1, 2, 1, 3, want=1, held=1)
    do("matches", 2, 1, 3, 1, 2, 3, want=1)
    do("matches", 2, 1, 3, 1, 2, 4, want=0, held=0)
    do("advance", 77, 3, want=0, tick=4)
    do("withdraw", 77, 4, 9, want=1)
    do("offer", 77, 4, 9, 1, 2, 0, 4, 5, want="stale")

    tape.group = "reload, identical fields, actor migration"
    for i in (3,4):
        do("new", 55, 4, 2, want="ok", held=0)
        do("publish", 55, 2, 9, 1, 1, want=1)
        do("offer", 55, 1, 1, 2, 9, 0, 1, 10, want="queued")
        do("resolve", 55, 1, want=1, held=1)
        do("get", i, 55, 1, 1, 1, want=1)
    do("matches", 3, 1, 1, 2, 9, 1, want=0, held=1)
    do("matches", 4, 1, 1, 2, 9, 1, want=1)
    do("reset", 55, want=0, held=1)
    do("reset", 56, want=1, epoch=56, held=0, tick=0)
    do("publish", 56, 2, 9, 1, 1, want=1)
    do("offer", 56, 1, 1, 2, 9, 0, 1, 10, want="queued")
    do("resolve", 56, 1, want=1)
    do("withdraw", 55, 1, 99, want=0, held=1)
    do("spend", 4, 1, 1, 2, 9, 1, want=0, held=1)
    do("get", 5, 56, 1, 1, 1, want=1)
    do("offer", 56, 1, 2, 3, 9, 0, 2, 10, want="invalid", held=0)
    do("spend", 5, 1, 1, 2, 9, 2, want=0)

    tape.group = "interleaving with stop or replacement"
    for withdraw_first in (0, 1):
        do("new", 1, 3, 1, want="ok")
        do("publish", 1, 1, 1, 1, 0, want=1)
        do("offer", 1, 2, 1, 1, 1, 1, 0, 5, want="queued")
        do("resolve", 1, 0, want=1)
        if withdraw_first:
            do("withdraw", 1, 2, 1, want=1)
        do("offer", 1, 1, 1, 1, 1, 0, 1, 8, want="queued")
        if not withdraw_first:
            do("withdraw", 1, 2, 1, want=1)
        do("resolve", 1, 1, want=1)
        do("get", 1, 1, 1, 1, 1, want=1)
        do("publish", 1, 1, 2, 1, 1, want=1, held=0)
        do("spend", 1, 1, 1, 1, 1, 1, want=0)
        do("offer", 1, 2, 2, 1, 2, 1, 2, 5, want="queued")
        do("publish", 1, 1, 3, 1, 2, want=1)
        do("offer", 1, 3, 1, 1, 3, 0, 2, 8, want="queued")
        do("resolve", 1, 2, want=1)
        do("get", 3, 1, 3, 1, 2, want=1)
        do("publish", 1, 1, 3, 0, 2, want=1, held=0)
        do("publish", 1, 1, 3, 1, 3, want=0, held=0)
        do("publish", 1, 1, 4, 1, 3, want=1)
        do("offer", 1, 2, 3, 1, 4, 1, 3, 5, want="queued")
        do("resolve", 1, 4, want=0, held=0)
        do("get", 3, 1, 2, 3, 4, want=0)

    tape.group = "integer and capacity bounds"
    do("new", LIMIT, 256, 65536, want="ok")
    do("publish", LIMIT, 65536, LIMIT, 1, LIMIT-1, want=1)
    do("offer", LIMIT, 257, 1, 65536, LIMIT, 3, LIMIT-1, 1, want="invalid")
    do("offer", LIMIT, 3, 1, 65536, LIMIT, 3, LIMIT-1, 2, want="invalid")
    do("offer", LIMIT, 256, LIMIT, 65536, LIMIT, 3, LIMIT-1, 1, want="queued")
    do("resolve", LIMIT, LIMIT-1, want=1, held=1)
    do("get", 7, LIMIT, 256, LIMIT, LIMIT-1, want=1)
    do("spend", 7, 256, LIMIT, 65536, LIMIT, LIMIT, want=0, held=0)
    do("publish", LIMIT, 65536, LIMIT, 0, LIMIT, want=1)
    do("publish", LIMIT, 65536, LIMIT, 1, LIMIT, want=0)

def ordered(tape):
    # An independent mathematical expectation, not a copy of the production loop.
    do = tape.add
    tape.group = "all arrival orders, rotation, no preemption"
    for perm in itertools.permutations((1,2,3,4)):
        do("new", 1, 4, 1, want="ok")
        do("publish", 1, 1, 1, 1, 0, want=1)
        for k, expected in enumerate((1,2,3,4,1,2,3,4)):
            for actor in perm:
                do("offer",1,actor,k+1,1,1,1,k,2,want="queued")
            do("resolve",1,k,want=1,held=1)
            for actor in perm:
                do("get",actor,1,actor,k+1,k,want=int(actor==expected))
            do("withdraw",1,expected,k+1,want=1,held=0)

    tape.group = "bounded contention"
    rng=random.Random(827063)
    for n in (2,8,64,256):
        do("new", 1, n, 10, want="ok")
        for turn in range(1,33):
            slots = list(range(1,11))
            for slot in slots:
                do("publish",1,slot,turn,1,turn,want=1)
            # New generation clears previous awards. Sorted cyclic lookup is the reference.
            if turn == 1:
                cursor={s:0 for s in slots}
            active={s:[] for s in slots}
            priorities={}
            order=list(range(1,n+1))
            rng.shuffle(order)
            for actor in order:
                slot=rng.choice(slots)
                priority=rng.randrange(4)
                priorities[actor]=priority
                active[slot].append(actor)
                do("offer",1,actor,turn,slot,turn,priority,turn,2,want="queued")
                if rng.randrange(9)==0:
                    do("withdraw",1,actor,turn,want=1)
                    active[slot].remove(actor)
            won={}
            for slot, offered in active.items():
                if not offered:
                    continue
                high=max(priorities[actor] for actor in offered)
                tied=sorted(actor for actor in offered if priorities[actor]==high)
                later=[actor for actor in tied if actor>cursor[slot]]
                first=later[0] if later else tied[0]
                won[first]=slot
                cursor[slot]=first
            do("resolve",1,turn,want=len(won),held=len(won))
            for actor in order:
                do("get",actor,1,actor,turn,turn,want=int(actor in won))
            for actor,slot in won.items():
                do("matches",actor,actor,turn,slot,turn,turn,want=1)
                if turn%3==0:
                    do("spend",actor,actor,turn,slot,turn,turn,want=1)
                    do("spend",actor,actor,turn,slot,turn,turn,want=0)
                    do("publish",1,slot,turn,1,turn,want=0)


def run(cmd, cwd):
    out = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180,
                         env={**os.environ, "DOTNET_CLI_TELEMETRY_OPTOUT": "1"})
    if out.returncode or b"ERROR:" in out.stdout:
        raise RuntimeError(out.stdout.decode("utf8","replace")[-1800:])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, help="Optional Godot 4.8 console executable")
    args = parser.parse_args()
    tape=Tape()
    lifecycle(tape)
    ordered(tape)
    cache=ROOT/".artifacts"
    cache.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache) as name:
        project=Path(name).resolve()
        cs=project/"claims"/"checks"
        cs.mkdir(parents=True)
        for f in ("Program.cs","Checks.csproj","check.gd"):
            shutil.copyfile(HERE/f,cs/f)
        for f in ("ClaimBoard.cs","claim_board.gd"):
            shutil.copyfile(HERE.parent/f,cs.parent/f)
        (project/"project.godot").write_bytes(b'config_version=5\n[application]\nconfig/name="Claim checks"\n')
        data=project/"events.txt"
        data.write_bytes(("\n".join(tape.lines)+"\n").encode("ascii"))
        run(["dotnet","restore","Checks.csproj","--configfile",ROOT/"NuGet.Config"],cs)
        run(["dotnet","build","Checks.csproj","-c","Release","--no-restore"],cs)
        run(["dotnet","bin/Release/net10.0/Checks.dll",data,project/"cs.txt"],cs)
        cs_rows=(project/"cs.txt").read_text("ascii").splitlines()
        tape.validate(".NET",cs_rows)
        if args.engine:
            run([args.engine.resolve(),"--headless","--path",project,"--script","res://claims/checks/check.gd","--",data,project/"gd.txt"],project)
            gd_rows=(project/"gd.txt").read_text("ascii").splitlines()
            tape.validate("Godot",gd_rows)
            if cs_rows != gd_rows:
                raise ValueError("cross-engine trace diverged")
        digest=hashlib.sha256(("\n".join(cs_rows)+"\n").encode("ascii")).hexdigest()
        print("PASS",len(tape.lines),"host operations, 24 permutations, up to 256 actors;",
              ".NET + Godot" if args.engine else ".NET only",digest)


if __name__ == "__main__":
    main()
