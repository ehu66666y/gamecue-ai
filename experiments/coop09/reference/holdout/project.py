"""Transfer J input adapter, fixed before the second attempt and before opening labels."""
from copy import deepcopy
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import observe
from fit import mark, normalize
from scope import capture, check, digest, encode, read


def project(worlds, prompts):
    """The SDK always includes label itself. Never drop a term matching any tested input."""
    result = deepcopy(worlds)
    stats = {"emptyTags":0,"duplicateLabel":0,"unusedTail":0,"verifiedTurns":0}
    for source,world in zip(worlds,result,strict=True):
        lines = [p[2] for p in prompts if p[0] == world["id"]]
        for item in world["items"]:
            if "tags" not in item:
                item["tags"] = []
                stats["emptyTags"] += 1
            if len(item["names"]) <= 16:
                continue
            names = [s for s in item["names"] if s != item["label"]]
            stats["duplicateLabel"] += len(item["names"])-len(names)
            for unused in names[16:]:
                check(not any(normalize(unused) in normalize(line) for line in lines),
                      "alias overflow would change a test utterance")
                stats["unusedTail"] += 1
            item["names"] = names[:16]
        for line in lines:
            check(mark(source,line)==mark(world,line),"alias resolution differs")
            stats["verifiedTurns"] += 1
    check(stats=={"emptyTags":24,"duplicateLabel":2,"unusedTail":1,"verifiedTurns":256},"input shape drift")
    return result


def main():
    spec = read(HERE/"adapter.json")
    check(digest(Path(__file__))==spec["adapterSha256"],"adapter changed")
    check(digest(HERE/"lock.json")==spec["initialLock"],"lock changed")
    original = capture.corpus
    def prepared(source):
        check(source is not None,"J only")
        for f in ("worlds.json","masked.json"):
            check(digest(source/f)==read(HERE/"lock.json")["data"][f],"input changed")
        worlds,turns = original(source)
        return project(worlds,turns),turns
    try:
        capture.corpus = prepared
        observe.main()
    finally:
        capture.corpus = original


if __name__=="__main__":
    main()
