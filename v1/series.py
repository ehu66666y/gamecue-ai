"""Run the same prospective protocol under a new public study identifier.

Usage: python -ISB -X utf8 v1/series.py 4cd assess freeze ...
The two roles in each run are still called A (fiction) and B (everyday).
The scorer, projections and gates are copied without changing a byte.
"""
from __future__ import annotations

from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE / "assessment"
SERIES = tuple("4" + a + b for a, b in zip("acegikmoqsuwy", "bdfhjlnprtvxz", strict=True))


def contents(code):
    if code not in SERIES:
        raise ValueError("Unsupported assessment series")
    for file in ("assess.py", "form.py", "runtime.py", "ledger.py", "scores.py",
                 "overview.py", "PROTOCOL.md", "PROTOCOL.zh-CN.md", "ROLES.md", "ROLES.zh-CN.md"):
        body = (ORIGINAL / file).read_bytes()
        if file == "ledger.py":
            if body.count(b"prospective-4AB") != 2:
                raise ValueError("Unexpected study identifiers")
            body = body.replace(b"prospective-4AB", b"prospective-" + code.upper().encode("ascii"))
        if code != SERIES[0] and file.startswith("PROTOCOL"):
            _, rest = body.split(b"\n", 1)
            title = (f"# GameCue {code.upper()} 验收协议（A 组与 B 组）" if ".zh-CN" in file else
                     f"# GameCue assessment {code.upper()} (panels A and B)")
            body = title.encode("utf8") + b"\n" + rest
        yield file, body


def prepare(root, code, *, public=False):
    # No symlinks, no checkout and no absolute paths in the frozen source.
    by_name = dict(contents(code))
    folder = root / "v1/assessment"
    folder.mkdir(parents=True, exist_ok=False)
    for name, data in by_name.items():
        (folder / name).write_bytes(data)
    if public:
        # The exclusion compiler reads only the public side of the 3.x
        # panels. No old predictions, author keys or model weights are staged.
        base = Path("next/transfer")
        for pair in ("ab", "cd", "ef", "gh", "ij", "kl", "mn", "op"):
            for panel in pair.upper():
                rel = base / ("3" + pair) / panel / "open"
                (root / rel).mkdir(parents=True)
                for file in ("worlds.json", "masked.json", "follow.json"):
                    (root / rel / file).write_bytes((HERE.parent / rel / file).read_bytes())
    return folder


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in SERIES or sys.argv[2] not in ("assess", "overview", "regression"):
        raise SystemExit(__doc__)
    code, program = sys.argv[1:3]
    if program == "assess" and sys.argv[3:4] == ["dry-run"]:
        raise SystemExit("Use assessment/assess.py for a 3OP rehearsal.")
    with TemporaryDirectory(prefix="gamecue-study-") as path:
        folder = prepare(Path(path), code, public=program == "assess" and sys.argv[3:4] == ["freeze"])
        sys.path.insert(0, str(folder))
        if program == "regression":
            # Pin the identifier-bearing source before loading the historical
            # regression driver. All other imported modules are byte-identical.
            import ledger
            if ledger.HERE != folder.resolve():
                raise ValueError("Wrong assessment source")
            script = HERE / "regression.py"
        else:
            script = folder / (program + ".py")
        sys.argv = [str(script), *sys.argv[3:]]
        runpy.run_path(str(script), run_name="__main__")


if __name__ == "__main__":
    main()
