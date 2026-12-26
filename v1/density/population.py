"""A bounded local view of a populated map. The host never receives an utterance."""
from dataclasses import dataclass
from hashlib import sha256
import json
import math
from pathlib import Path
from time import perf_counter_ns

ARCHIVE = Path(__file__).resolve().parents[2] / "next/transfer/3ab"
PINS = {
    "A/open/worlds": "3efb15236a821511896e9b969aee0fe1df5aa537e5e147e823bc0f5b84710a6d",
    "A/sealed/cases": "d8297432e15b310423e23ae40248a05da345fcf35fc316ce1e54e87167f271f5",
    "A/sealed/answers": "c3110797b6107428718fa9f8d9473494c88c4f600bbaabc1fd36f068069bc501",
    "A/sealed/seeds": "a6232dd32dd31ce997e4dc5931d95719b4d0bf640e593e687365fa9bdf634ea8",
    "B/open/worlds": "7c237b8d8eab7f769c4705c5dbe290d0da8b60710a264738d599872a45313c12",
    "B/sealed/cases": "0feb3fca90cc56ea7ba6be6cdb86c6437fff9081f67b419886af4c5fc8f78cce",
    "B/sealed/answers": "9559892e6965a57a57b96e4e004d1f4e7858fc46a09980aa167334f30d7a0e1f",
    "B/sealed/seeds": "eec0dfcabc381883cc23885726edcdc3707f22d783d1ff21950a9b4f41a58302",
}
LIMIT = 128
SIZES = (6, 32, 64, LIMIT)
CELL = 12
RANGE = 10
WALL = 8.5
CONE_COS = 0.25
REPEATS = 64


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def archive(root=ARCHIVE):
    """Select a priori by the public 0.9.7 category, never by candidate response."""
    worlds, requests = [], []
    source = {}
    for path, digest in PINS.items():
        raw = (root / (path + ".json")).read_bytes().replace(b"\r\n", b"\n")
        require(sha256(raw).hexdigest() == digest, "unexpected public archive " + path)
        source[path] = json.loads(raw)
    for group in ("A", "B"):
        worlds.extend(source[group + "/open/worlds"])
        for ix, r in enumerate(source[group + "/sealed/cases"], 1):
            if r[-1] in ("named", "cancel", "ambiguous", "report", "aside"):
                requests.append((f"{group}/cases/{ix}", [*r[:4], "", *r[4:]], ["", ""]))
        answers, seeds = (source[group + "/sealed/" + name] for name in ("answers", "seeds"))
        for ix, (r, seed) in enumerate(zip(answers, seeds, strict=True), 1):
            if r[-1] == "pronoun":
                requests.append((f"{group}/answers/{ix}", r, seed))
    require(len(worlds) == 8 and len(requests) == 384, "public fixture counts")
    return worlds, requests


def percentiles(samples):
    values = sorted(samples)
    require(len(values) > 0 and all(math.isfinite(v) and v >= 0 for v in values), "invalid timings")
    return dict(samples=len(values), **{
        "p" + str(p): round(values[math.ceil(p * len(values) / 100) - 1], 3)
        for p in (50, 95, 99, 100)
    })


@dataclass(frozen=True, slots=True)
class Prop:
    slot: int
    x: float
    z: float
    item: dict


def extra(serial, x, z, verbs):
    distance = math.hypot(x, z)
    names = [f"fixture {serial:05d}", f"陈设{serial:05d}"]
    return Prop(serial, x, z, dict(
        id=f"prop_{serial:05d}", label=names[0], names=names, verbs=verbs, generation=83 + serial,
        horizontal=x, alignment=z / distance, distance=distance, player_distance=math.hypot(x, z + 1)
    ))


class Level:
    """Static grid, actor at (0, 0) looking along +Z, side and rear clutter, movable covers."""

    def __init__(self, world):
        self.world = world
        self.cells = {}
        self.props = []
        verbs = sorted(world["verbs"])
        require(len(world["items"]) == SIZES[0], "unexpected base size")
        for slot, item in enumerate(world["items"], 1):
            self.add(Prop(slot, item["horizontal"], item["alignment"] * item["distance"], item))
        # The 129th prop is reserved for an explicit overflow control. Each opens behind
        # a separate cover. All permit every verb, so permissions cannot isolate a target.
        for i in range(LIMIT + 1 - SIZES[0]):
            self.add(extra(SIZES[0] + 1 + i, (i % 13 - 6) * 0.46, 2.25 + i // 13 * 0.46, verbs))
        for cx in range(-8, 8):
            for cz in range(-8, 8):
                for n in range(128):
                    x = CELL * (cx + ((n % 16) + 0.5) / 16)
                    z = CELL * (cz + ((n // 16) + 0.5) / 8)
                    if cz == 0 and cx in (-1, 0):
                        # Foreground aisle ends at a wall. Keep the first row on
                        # either edge outside the cone, but within the range circle.
                        if n // 16 == 0 and abs(x) > 4:
                            z = 0.55
                        else:
                            z = WALL + (n // 16 + 0.5) * 0.4
                    self.add(extra(len(self.props) + 1, x, z, verbs))
        require(len(self.props) == 32897 and len(self.cells) == 256, "wrong map population")
        require(len({p.item["id"] for p in self.props}) == len(self.props), "duplicate id in map")

    def add(self, prop):
        self.props.append(prop)
        cell = math.floor(prop.x / CELL), math.floor(prop.z / CELL)
        self.cells.setdefault(cell, []).append(prop)

    def nearby(self):
        reach = range(math.floor(-RANGE / CELL), math.floor(RANGE / CELL) + 1)
        for cx in reach:
            for cz in reach:
                yield from self.cells.get((cx, cz), ())

    def view(self, opened, covered="", *, full_scan=False):
        """No text or permissions considered. Return all observed identities or fail closed."""
        selected = []
        ranged = angled = hidden = 0
        for prop in (self.props if full_scan else self.nearby()):
            square = prop.x * prop.x + prop.z * prop.z
            if square > RANGE * RANGE:
                ranged += 1
            elif prop.z <= 0 or prop.z * prop.z < square * CONE_COS * CONE_COS:
                angled += 1
            elif (prop.z >= WALL or opened < prop.slot <= LIMIT + 1 or
                  prop.item["id"] == covered):
                hidden += 1
            else:
                selected.append(prop)
        if len(selected) > LIMIT:
            raise OverflowError("more than 128 visible objects, withhold the complete frame")
        selected.sort(key=lambda p: p.slot)
        return [p.item for p in selected], dict(
            outsideRange=ranged, outsideCone=angled, occluded=hidden, visible=len(selected),
            scanned=ranged + angled + hidden + len(selected)
        )

    def verify(self, size, covered=""):
        observed, counts = self.view(size, covered)
        exact, _ = self.view(size, covered, full_scan=True)
        require(observed == exact, "grid missed a visible identity")
        require(len(observed) == size - bool(covered), "unexpected visibility count")
        require(counts["scanned"] == 641 and all(counts.values()), "incomplete culling")
        return observed, counts

    def measure(self, bank, *, timed=True):
        result = dict(id=self.world["id"], objects=len(self.props), sizes={})
        for size in SIZES:
            _, counts = self.verify(size)
            result["sizes"][size] = counts
        for i in range(REPEATS if timed else 0):
            for j in range(len(SIZES)):
                size = SIZES[(i + j) % len(SIZES)]
                start = perf_counter_ns()
                frame, counts = self.view(size)
                elapsed = perf_counter_ns() - start
                require(counts == result["sizes"][size] and len(frame) == size, "unstable selection")
                bank[size].append(elapsed)
        try:
            self.view(LIMIT + 1)
        except OverflowError:
            return dict(result, refused129=True)
        raise ValueError("visible overflow was silently truncated")


def variant(level, size, kind, pair):
    """Prepare a fixture state before reading. Collisions reuse public aliases, never object IDs."""
    verb, target = pair
    items, _ = level.verify(size, target if kind == "occluded" else "")
    if kind == "occluded":
        require(target and all(i["id"] != target for i in items), "covered target leaked")
    elif kind in ("collision", "revoked"):
        ix = next(i for i, obj in enumerate(items) if obj["id"] == target)
        obj = items[ix]
        require(verb in obj["verbs"] and len(obj["verbs"]) > 1, "invalid test permission")
        if kind == "collision":
            require(size > SIZES[0] and ix != len(items) - 1, "no space for a duplicate")
            items[-1] = dict(items[-1], label=obj["label"], names=obj["names"], verbs=obj["verbs"])
        else:
            items[ix] = dict(obj, verbs=[v for v in obj["verbs"] if v != verb])
    else:
        require(kind == "normal", "unknown fixture")
    # Public words include the six base object names even when a prop vanishes.
    # Neither the map's unseen IDs nor its transforms are passed to the SDK.
    nouns = sorted({n for obj in [*level.world["items"], *items] for n in obj["names"]})
    return dict(level.world, items=items, public_nouns=nouns)
