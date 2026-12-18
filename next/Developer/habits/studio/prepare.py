"""Studio study inputs, deterministic prompt replay and optional local host checks."""
from pathlib import Path
import json
import re
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import sys

HERE = Path(__file__).resolve().parent
EDGE = HERE.parents[1]
sys.path[:0] = [str(HERE), str(EDGE)]
import train
from train import CHOICES, HABITS, INTENTS, PROFILE, TRANSFER, digest, encode, teach
from teach import require
from direction import check as direction
from habits import check as habits
from round2 import swap_check as worker

LOCAL = ("legacy", "studio")
REMOTE = ("canonical", "veto")
HOSTS = ("dotnet", "unity_mono", "godot")
CONTEXT = ("scene", "plot", "beat", "tone")
INPUT = "open/cues.json"
KEY = "sealed/preferences.json"
NOTE = "sealed/README.md"
KIT_SHA = "fc3ee3ccb3f60d9dfdfee9db276f028cc9719a1b1a5212fcc608e15ddb3a5ca7"


def snapshot():
    names = ["habits/studio/" + name for name in
             (*train.SHEETS, "studio.gch", "development.json", "train.py", "prepare.py", "blind.py",
              "test.py", "PROTOCOL.md")]
    names += ["habits/" + name for name in ("example.gch", "teach.py", "check.py",
              "runtime/GestureHabits.cs", "runtime/gesture_habits.gd", "checks/Probe.cs.inc",
              "checks/probe.gd.inc")]
    names += ["direction/" + name for name in ("check.py", "tests/DirectionChecks.cs",
              "tests/direction_checks.gd", "runtime/GestureDirection.cs", "runtime/gesture_direction.gd",
              "transfer/open/cues.json")]
    names += ["round2/swap_check.py"]
    return {k: digest((EDGE / k).read_bytes()) for k in sorted(names)}


def check_freeze():
    frozen = (HERE / "frozen.json").read_bytes()
    require(frozen == encode(snapshot()), "Study files changed since freeze")
    model, _ = train.fit()
    require(teach.dumps(model).encode("ascii") == PROFILE.read_bytes(), "Profile does not reproduce")
    return digest(frozen)


def marker(text):
    return (isinstance(text, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,30}", text)
            and all(token not in text for token in ("slot", "world", *CHOICES)))


def validate(cues):
    require(len(teach.indexed(cues)) == 60, "Expected 60 unique cues")
    previous = teach.rows(TRANSFER / INPUT)
    seen_scenes = {c["scene"] for c in previous}
    seen_beats = {c["beat"] for c in previous + train.corpus()[0]}
    for i, cue in enumerate(cues):
        n = i % 12
        pos = f"cue {i+1}"
        require(set(cue) == {"id", *CONTEXT, "traits", "played", "choices"}, pos + " fields")
        require(type(cue["traits"]) is list and len(cue["traits"]) == 2 and
                all(marker(x) for x in [cue["id"], *[cue[k] for k in CONTEXT], *cue["traits"]]) and
                len(set(cue["traits"])) == 2, pos + " markers")
        require(cue["choices"] == list(CHOICES) and type(cue["played"]) is list and
                all(x in CHOICES for x in cue["played"]), pos + " choices or receipts")
        if not n:
            require(cue["scene"] not in seen_scenes, pos + " needs a new scene")
            seen_scenes.add(cue["scene"])
        else:
            require(cue["scene"] == cues[i-1]["scene"], pos + " scene order")
        if n in (1, 3):
            require(all(cue[k] == cues[i-1][k] for k in (*CONTEXT, "traits")) and
                    len(cue["played"]) == 3 and len(set(cue["played"])) == 1, pos + " history pair")
        else:
            require(len(cue["played"]) <= (0 if n < 4 else 2), pos + " history length")
            require(cue["beat"] not in seen_beats, pos + " previously used beat")
            seen_beats.add(cue["beat"])


def study(root, reveal=False):
    ids = teach.rows(root / "commitments.json")
    require(type(ids) is dict and set(ids) in ({INPUT, KEY}, {INPUT, KEY, NOTE}) and
            all(type(d) is str and re.fullmatch("[0-9a-f]{64}", d) for d in ids.values()),
            "Expected writer's SHA-256 commitments")
    for path in ids:
        if reveal or path == INPUT:
            require(digest((root / path).read_bytes()) == ids[path], "Changed " + path)
        else:
            require(not (root / path).exists(), "Answer material already present")
    require(not (root / NOTE).exists() or NOTE in ids, "Uncommitted author note")
    cues = teach.rows(root / INPUT)
    validate(cues)
    keys = None
    if reveal:
        keys = teach.rows(root / KEY)
        require(len(teach.indexed(keys)) == 60 and all(
            set(k) == {"id", "intent", "reason"} and k["id"] == c["id"] and k["intent"] in INTENTS
            and type(k["reason"]) is str and k["reason"].strip()
            for k, c in zip(keys, cues, strict=True)), "Expected one ordered key and reason per cue")
    return cues, ids, keys


def models():
    return {name: teach.loads(teach.read(path, teach.MAX_BYTES)) for name, path in
            zip(LOCAL, (HABITS / "example.gch", PROFILE), strict=True)}


def ordered(cue, order):
    return dict(cue, choices=cue["choices"][::-1]) if order else cue


def local_cases(cues, heads):
    for i, cue in enumerate(cues):
        for order in (0, 1):
            for name in LOCAL if (i + order) % 2 == 0 else LOCAL[::-1]:
                yield i, name, order, heads[name], ordered(cue, order)


def plan(cues):
    for i in range(len(cues)):
        # Cross the two binary factors. Each arm and each order starts equally often.
        for j, arm in enumerate(REMOTE if i % 2 == 0 else REMOTE[::-1]):
            first = (i // 2 + j) % 2
            for order in (first, 1-first):
                yield i, arm, order


def prompt(cue, options):
    if not options:
        return None
    context = {k: cue[k] for k in CONTEXT}
    recent = [dict(kind="played", id=name, **context, age_s=j*5)
              for j, name in enumerate(reversed(cue["played"]), 1)]
    memory = []
    for name in (*CHOICES, "none"):
        ages = [r["age_s"] for r in recent if r["id"] == name]
        memory.append(dict(id=name, count=len(ages), weight=sum(3600000 // (3600+s) for s in ages)))
    packet = dict(v=1, traits=cue["traits"], choices=sorted(options), recent=recent, habits=memory, **context)
    return json.dumps(packet, separators=(",", ":"))


def replay(cues):
    heads = models()
    scores = {(i, arm, order): teach.scores(head, cue)
              for i, arm, order, head, cue in local_cases(cues, heads)}
    wires = {}
    for i, arm, order in plan(cues):
        options = ordered(cues[i], order)["choices"] if arm == "canonical" else scores[i, "studio", order]
        wires[i, arm, order] = prompt(cues[i], options)
    return scores, wires


def attest(scores, wires, system):
    require(digest(system.encode("ascii")) == direction.PROMPT_SHA == worker.INSTRUCTIONS_SHA256,
            "System instruction drift")
    expected = []
    for row in scores.values():
        name, strength = next(iter(row.items()), ("still", 0))
        expected.append(f"H|1|{name}|{strength}\n")
    return dict.fromkeys(HOSTS, dict(habits=digest("".join(expected).encode()),
                                    direction=digest(encode([system, list(wires.values())]))))


def check_kit(kit):
    contents = (kit / "SHA256SUMS.txt").read_bytes()
    require(digest(contents) == KIT_SHA, "Use the pinned development kit")
    hashes = {name: sha for sha, name in (line.split("  ", 1) for line in contents.decode().splitlines())}
    for stem in direction.SOURCES:
        if stem == "GestureDirection":
            continue
        snake = re.sub(r"(?<!^)([A-Z])", r"_\1", stem).lower()
        for name in (f"CSharp/Runtime/{stem}.cs", f"Godot/addons/gamecue_reader/{snake}.gd"):
            require(digest((kit / name).read_bytes()) == hashes[name], "Kit source mismatch " + name)


def hosts(args, cues):
    """Compare real host results to independent Python replay before launching any story worker."""
    kit = args.kit.resolve(strict=True)
    check_kit(kit)
    scores, wires = replay(cues)
    suite = habits.Suite()
    for i, name, order, head, cue in local_cases(cues, models()):
        suite.case(None, teach.dumps(head), cue)
    cases = []
    for i, arm, order in wires:
        cue = ordered(cues[i], order)
        proposal = None if arm == "canonical" else scores[i, "studio", order]
        cases.append(direction.Case(ids=tuple(cue["choices"]), traits=tuple(cue["traits"]),
                     played=tuple(cue["played"]), context=tuple(cue[k] for k in CONTEXT),
                     scores=proposal, weeks=None))
    tools = dict(dotnet=args.dotnet, unity_mono=args.editor, godot=args.engine)
    args.scratch.mkdir(parents=True, exist_ok=True)
    traces = {}
    for name, tool in tools.items():
        with TemporaryDirectory(dir=args.scratch) as temp:
            base = Path(temp).resolve()
            tool = tool.resolve(strict=True)
            local, stage = base / "local", base / "stage"
            local.mkdir()
            stage.mkdir()
            result = habits.verify(suite, local, SimpleNamespace(kit=kit, direction=None), name, tool)
            cmd = direction.build(stage, kit, name, tool)
            source, output = stage / "rows.tsv", stage / "out.tsv"
            source.write_bytes("".join("\t".join(row.fields()) + "\n" for row in cases).encode("ascii"))
            log = direction.run(stage, [*cmd, source, output])
            require(log.splitlines().count("DIRECTION_OK") == 1, name + " host failure")
            system, *lines = output.read_text("ascii").splitlines()
            actual = []
            for row, expected in zip(lines, wires.values(), strict=True):
                state, decision, raw, text, _, _ = row.split("\t")
                if expected is None:
                    require((state, decision, raw, text) == ("guarded", "", "", ""), name + " skip")
                else:
                    require(state == "visible" and decision == json.loads(expected)["choices"][0]
                            and text == expected, name + " wire mismatch")
                actual.append(text or None)
            traces[name] = dict(habits=result["sha256"], direction=digest(encode([system, actual])))
            require(traces[name] == attest(scores, wires, system)[name], name + " trace mismatch")
            print(name, result["version"], len(scores), "local and", len(actual), "direction checks", flush=True)
    return system, traces
