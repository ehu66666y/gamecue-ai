"""Build an isolated variant of the locked H readers. No changes to the SDK or H."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
import re
import sys
from textwrap import indent

HERE = Path(__file__).resolve().parent
ROUTING = HERE.parent / "routing"
sys.path.insert(0, str(ROUTING))
import capture
import emit
import accelerate

check, digest, encode, read = capture.check, capture.digest, capture.encode, capture.read


def once(value, old, new):
    check(value.count(old) == 1, "unexpected reader change at " + old[:38])
    return value.replace(old, new)


def merged():
    """Expand only host-defined distance and gaze axes. Never infer a new coordinate."""
    sy = read(ROUTING / "signals.json")
    extra = read(HERE / "syntax.json")
    check(not set(extra).intersection(sy), "duplicate rule")
    sy.update(extra)
    for old, additions in (
        ("Spatial", ("Direction", "ByActor", "ByPlayer")),
        ("ActorNear", ("ByActor",)),
        ("PlayerNear", ("ByPlayer",)),
    ):
        sy[old] = "(?:" + "|".join([sy[old]] + [sy[k] for k in additions]) + ")"
    for name in ("ByActor", "ByPlayer"):
        del sy[name]
    sy["Boundary"] = "(?:" + sy["Boundary"] + "|(?:这[次回]|这次要|这次选|看[见到]|见[着到]|注意到|发现|刚选|刚提到|刚挑|挑了|选了|见过|确认过|照顾|找到|找到了)$)"
    sy["MissingTail"] = once(sy["MissingTail"], "under|near", "under(?:neath)?|near")
    return sy


def updated(cs):
    name = "SpeechReader.cs" if cs else "speech_reader.gd"
    original = (ROUTING / name).read_text("utf8")
    pad = "            " if cs else "\t"
    start = pad + ('if (Said(S.Stop))' if cs else 'if _head.has("Stop",line):')
    end = pad + ('if (first.Route == "preview")' if cs else 'if first.route == "preview":')
    fragment = HERE / ("choose.cs.inc" if cs else "choose.gd.inc")
    begin = original.index(start)
    after = original.index(end, begin)
    source = original[:begin] + indent(fragment.read_text("utf8").rstrip(), pad) + "\n" + original[after:]
    tail = " };" if cs else "]"
    for old, addition in [
        ("S.PlayerFar" if cs else '"PlayerFar"', "S.Direction" if cs else '"Direction"'),
        ('"the one farthest from me"', '"the one under the crosshair"'),
        ('"player_far"', '"gaze"'),
    ]:
        source = once(source, old + tail, old + "," + addition + tail)
    return name, source


def materialize(dest, indexed=True):
    dest.mkdir()
    # Keep the feature hash and score scaling identical to the published H reader.
    for path in (ROUTING / "SpeechHead.cs", ROUTING / "speech_head.gd"):
        (dest / path.name).write_bytes(path.read_text("utf8").encode())
    (dest / "signals.json").write_bytes(encode(merged()))
    old = emit.HERE
    try:
        emit.HERE = dest
        generated = emit.generate()
    finally:
        emit.HERE = old
    generated.update(updated(cs) for cs in (True, False))
    cs = (HERE / "choose.cs.inc").read_text("utf8")
    gd = (HERE / "choose.gd.inc").read_text("utf8")
    left = Counter(re.findall(r"\bS\.([A-Z]\w*)", cs))
    right = Counter(re.findall(r'_head\.has\("([A-Z]\w*)"', gd))
    check(left == right and set(left) <= set(merged()), "decision tables differ")
    if indexed:
        accelerate.generate(generated, merged())
    for name, content in generated.items():
        (dest / name).write_bytes(content.encode())


@contextmanager
def variant(dest, indexed=True):
    """Single-process staging context. All compilations still use the frozen drivers."""
    materialize(dest, indexed)
    previous = capture.HERE
    try:
        capture.HERE = dest
        yield dest
    finally:
        capture.HERE = previous


def fingerprints():
    frozen = capture.sources()
    check(sha256(encode(frozen)).hexdigest() == read(capture.LOCK)["sourceDigest"], "H source drift")
    paths = ("materialize.py", "choose.cs.inc", "choose.gd.inc", "syntax.json", "study.py", "accelerate.py")
    verifier = ROUTING/"checks/lanes/proof.py"
    frozen["intent/checker"] = sha256(verifier.read_text("utf8").encode()).hexdigest()
    frozen.update({"intent/" + f:sha256((HERE/f).read_text("utf8").encode()).hexdigest() for f in paths})
    with TemporaryDirectory() as scratch:
        d = Path(scratch) / "generated"
        materialize(d)
        frozen.update({"generated/" + p.name:digest(p) for p in d.iterdir()})
    return frozen
