"""Read-only lock verification and negative controls for the checked-in development record."""

import argparse
from copy import deepcopy
import hashlib

from audit import audit, check, inputs, load
from project import project_offer
from study import ARCHIVE, HERE, PUBLIC, inspect, method_hashes, sha


def method_digest():
    lines = [f"{name} {digest}" for name, digest in sorted(method_hashes().items())]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest().upper()


def controls():
    """Check that independent replay fails on inconsistent traces without changing a saved file."""
    data = load(HERE / "development/raw.json")
    rows, batches = inputs(PUBLIC, ARCHIVE)
    tests = 0

    def rejects(edit):
        nonlocal tests
        run = deepcopy(data)
        raw = next(x for x in run["runs"] if x["mode"] == "raw")
        edit(raw, raw["rows"][0])
        try:
            audit(run, rows, batches, ARCHIVE)
        except ValueError:
            tests += 1
        else:
            raise RuntimeError("Corrupted evidence accepted")

    rejects(lambda worker, row: worker["rows"].pop())
    rejects(lambda worker, row: worker.update(reversed=0))
    rejects(lambda worker, row: row["vote"].update(reason="invented"))
    rejects(lambda worker, row: row["evidence"]["full"].__setitem__(0, row["evidence"]["full"][0] - 1))
    rejects(lambda worker, row: row["encodeUs"].__setitem__(0, row["totalUs"][0] + 1))
    print("Rejected", tests, "inconsistent traces")

    preview = dict(index=1, grammar=dict(route="preview", reason="name", target="x"), scope=[0], review=None)
    check(project_offer(preview, 2) == dict(index=1, grammar=preview["grammar"], scope=[]), "Private preview")
    question = dict(index=2, grammar=dict(route="clarify", reason="ambiguous", target=None),
                    scope=[1, 0], review={"scores": [7010, 7060]})
    check(project_offer(question, 2)["scope"] == [1, 0], "Offered indices")
    try:
        project_offer({**question, "review": None}, 2)
    except ValueError:
        print("Verified preview preservation, scope order and missing-review rejection")
    else:
        raise RuntimeError("Missing anonymous review accepted")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", required=True)
    parser.parse_args()
    frozen = load(HERE / "freeze.json")
    digest = method_digest()
    check(frozen["methodSha256"] == digest and frozen["sources"] == method_hashes(), "Method lock")
    for name in ("project.py", "verify.py", "development/raw.json", "development/seal.json",
                 "development/report.json"):
        check(frozen["files"][name] == sha(HERE / name), "Changed file " + name)
    inspect(argparse.Namespace(check=True, score=False, labels=None, transfer=None), PUBLIC, ARCHIVE,
            HERE / "development")
    controls()
    print("Method SHA-256", digest)


if __name__ == "__main__":
    main()
