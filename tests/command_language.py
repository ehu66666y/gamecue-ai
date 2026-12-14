"""Check both generated policies and exercise speech acts independently of object IDs."""
from itertools import product
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/gamecue_fit"))
import command_grammar as grammar  # noqa: E402


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def main():
    # The test always verifies. Invoking this file cannot rewrite engine code.
    for path in (grammar.CS, grammar.GD):
        marker = "        // " if path == grammar.CS else "# "
        data = path.read_text("utf8")
        body = data.split(marker + "BEGIN command_grammar.py\n")[1].split(marker + "END command_grammar.py\n")[0]
        require(body == "\n".join(grammar.code(path == grammar.CS)) + "\n", "Stale " + str(path))
    checks = (ROOT / "godot/tests/command_cases.txt").read_text("utf-8").splitlines()
    rows = [row.split("|") for row in checks if row and not row.startswith("#")]
    require(len(rows) >= 275 and all(len(row) == 3 for row in rows), "Missing shared cases")
    require(len({(o, t) for o, _, t in rows}) == len(rows), "Duplicate development cases")
    require({label for _, label, _ in rows} == {"none", "cancel", "clarify", "scan/a", "scan/b", "paint/b"},
            "Missing route")
    patterns = {k: re.compile(grammar.expand(v)) for k, v in grammar.PATTERNS.items()}
    require(next(iter(patterns)) == "halt", "Standalone stop must be the first pattern")
    count = 0
    for stem, prefix, tail in product(
        ("#V# #N#", "#N#", "#V# #N#, #V# #N#", "#V# the nearest #N#"),
        ("he said ", "假设你", "someone asked ", "next time ", "有人说", "why would you ", "怎么", "要是", "if "),
        ("", " please", "?", "吧", ", don't", ", not #N#", " instead"),
    ):
        text = grammar.expand(prefix + stem + tail)
        hit = lambda key: bool(patterns[key].search(text))
        for allowed in (False, True):
            v, n = text.count("\ue000"), text.count("\ue001")
            pick = grammar.policy(v > 0, n > 0, v > 1, n > 1, allowed, hit)
            require(pick.split(":")[0] in {"none", "cancel", "clarify"}, "Unsafe indirect slot combination")
            count += 1
    print(f"Shared command guards verified, {len(rows)} paired development cases, {count} indirect controls.")


if __name__ == "__main__":
    main()
