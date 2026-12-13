"""Make language drafts for human review. Never infer language labels from simulation results."""
import argparse
import json
from pathlib import Path
import re
import unicodedata


def check(ok, message):
    if not ok:
        raise ValueError(message)


def normalized(text):
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalnum())


def make(spec):
    check(spec["version"] == 1, "Unknown draft recipe")
    rows = []
    seen = set()
    for obj in spec["objects"]:
        verb = obj["verb"]
        check(re.fullmatch(r"[A-Za-z0-9._-]{1,16}", verb) and verb != "wait", "Bad verb")
        for lang, phrases in spec["phrases"][verb].items():
            check(lang in ("zh-CN", "en"), "Provide explicit templates for this language")
            for i, template in enumerate(phrases):
                check(template.count("{}") == 1, "Use one literal {} placeholder")
                for name in obj[lang]:
                    text = template.replace("{}", name)
                    variants = [text, "别" + text, "你能" + text + "吗？"] if lang == "zh-CN" else [
                        text, "don't " + text, "could you " + text + "?"]
                    for kind, phrase in zip(("request", "negation", "question"), variants):
                        if normalized(phrase) in seen:
                            continue
                        seen.add(normalized(phrase))
                        rows.append(dict(id=f"draft-{len(rows)+1:04}", family=f"{verb}-{lang}-{i}",
                                         kind=kind, language=lang, input=phrase, approved=False,
                                         expected=verb if kind == "request" else "wait"))
    check(rows, "No drafts")
    return {"version": 1, "labels": ["wait", *sorted({o["verb"] for o in spec["objects"]})], "rows": rows}


def export(data, protected):
    check(data["version"] == 1, "Unknown draft format")
    forbidden = {normalized(row["input"] if isinstance(row, dict) else row[0]) for row in protected}
    ids = set()
    out = []
    for row in data["rows"]:
        if row.get("approved") is not True:
            continue
        value = row["input"]
        check(isinstance(value, str) and 0 < len(value.encode("utf-16-le")) <= 512 and
              all(ord(c) >= 32 and c not in "<>" for c in value) and "```" not in value, "Invalid phrase")
        key = normalized(value)
        check(key and key not in forbidden, "Duplicate or protected phrase " + row["id"])
        check(row["expected"] in data["labels"] and row["language"] in ("en", "zh-CN")
              and re.fullmatch(r"[A-Za-z0-9._-]{1,64}", row["id"]) and row["id"] not in ids, "Bad reviewed row")
        forbidden.add(key)
        ids.add(row["id"])
        out.append({k: row[k] for k in ("id", "input", "language", "expected")})
    check(out, "Approve at least one row explicitly")
    return out


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--recipe", type=Path)
    mode.add_argument("--reviewed", type=Path)
    parser.add_argument("--exclude", action="append", type=Path, default=[])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.recipe:
        result = make(read(args.recipe))
    else:
        if not args.exclude:
            parser.error("Supply the protected evaluation inputs with --exclude")
        result = export(read(args.reviewed), [r for f in args.exclude for r in read(f)])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print("Wrote", len(result["rows"] if args.recipe else result), "rows")


if __name__ == "__main__":
    main()
