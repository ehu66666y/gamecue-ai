"""Link A2's first, unscored build to its reproducible staging run."""
from hashlib import sha256
import json
from pathlib import Path


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def read(file):
    return json.loads(file.read_bytes())


def require(ok, why):
    if not ok:
        raise ValueError(why)


def compare():
    folder = Path(__file__).resolve().parents[2] / "evidence/acting"
    before, after = folder / "a2-preflight", folder / "a2"
    signed = before / "signed-inputs.json"
    require(digest(signed) == "e4574b200cada618a5bc9e16f333a9b2c0bdcf1e14c24da24f5ee83806d0c22e",
            "Initial proof changed")
    for name, key in read(signed).items():
        directory = before if name in {"freeze.json", "writer.json"} else after
        require(digest(directory / name) == key, "Changed preflight input " + name)

    freeze = read(before / "freeze.json")["config"]
    actual = read(after / "freeze.json")["config"]
    # Only the project builder and the three affected project manifests differ.
    require(freeze.keys() == actual.keys() and
            {k for k in actual if actual[k] != freeze[k]} == {"templates", "method"}, "Other inputs changed")
    require(actual["method"].keys() == freeze["method"].keys() and
            {k for k in actual["method"] if actual["method"][k] != freeze["method"][k]} == {"study.py"},
            "Ballot or protocol changed")
    method = Path(__file__).resolve().with_name("study.py")
    body = method.read_bytes()
    require(digest(method) == actual["method"]["study.py"], "Staging code changed")
    original = body[:body.index(b"def staging(")] + body[body.index(b"def probe("):].replace(
        b"staging(", b"replay.prepare(")
    require(sha256(original).hexdigest() == freeze["method"]["study.py"], "Other study changes")
    require(digest(after / "writer.json") == "e945c6926f83a12e6ea02d95166e457878314d4b5292ad25bf276196bc50d0d7"
            and digest(after / "sealed.json") == "8e15a8f0cd512c0ae2be76b14512e5d46028fd9df37c2f0f1ed386d2b46482e6",
            "Rebuilt inputs changed")
    print("A2 preflight linked. Both ballots, evaluation and pinned runtime are unchanged.")


if __name__ == "__main__":
    compare()
