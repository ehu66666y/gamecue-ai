"""Procedural ring galleries and an independent set-based visibility oracle."""
from dataclasses import dataclass
from hashlib import sha256

ACTORS, RINGS, SLOTS, GROUP, WARM = 256, 256, 256, 8, 4
SEED = "gamecue-gallery-08-holdout-20261214"
DEV = "gamecue-gallery-08-development"
SCENES = (
    "quiet", "muffled", "echo", "crossed", "glimpse", "single", "lost", "expired",
    "eight", "thirty_two", "full", "saturated", "shutters", "withdrawn", "replaced",
    "split_sight", "anchor", "replay", "bad_refresh", "retry", "reacquire", "load",
    "old_epoch", "recover",
)
WIDTHS = (0, 0, 0, 0, 1, 1, 1, 1, 8, 32, 128, 128, 128, 128, 1, 1, 1, 1, 1, 1, 1, 0, 1, 8)
REJECT = {17: "stale", 18: "invalid_live", 19: "stale", 22: "scope"}
ACTOR_HEADER = ("step actor arc live pulses valid current prior count mask wrong next reason dir "
                "power age memory cues signal next_signal dir_signal power_signal leaks").split()
BATCH_HEADER = "step first n select_us encode_us sense_us total_us".split()


def draw(seed, *keys):
    """Stable across Python versions, independent of the order in which cases are visited."""
    key = "/".join(map(str, (seed, *keys))).encode("ascii")
    return sha256(key).digest()


def world(seed):
    # Spatial position -> object slot. Both drivers build the inverse index.
    return [sorted(range(SLOTS), key=lambda slot: draw(seed, "slot", ring, slot))
            for ring in range(RINGS)]


@dataclass(frozen=True)
class Query:
    step: int
    actor: int
    ring: int
    start: int
    arc: int
    shutter: int
    denied: int
    epoch: int
    revision: int
    tick: int
    seq: int
    flip: int


def query(seed, step, actor):
    # Hold the viewpoint fixed across related observations. Otherwise the actor
    # can move to a new ring, turn, and see a new procedural arrangement.
    scene = {6: 5, 7: 5, 11: 10, 12: 10, 13: 10, 17: 16, 19: 18, 22: 20}.get(step, step)
    key = draw(seed, "view", scene, actor)
    ring, start, flip = key[0], key[1], key[2] & 1
    shutter = 65535 if step in (6, 7) else 0
    denied = 255 if step == 13 else 0
    if step == 12:
        # Always include open and closed sectors and at least one forbidden group.
        shutter = (int.from_bytes(key[3:5], "big") | 1) & 0x7fff
        denied = (key[5] | 1) & 0x7f
    epoch = 2 if step in (21, 23) else 1
    stamp = {17: 16, 19: 18, 21: 0, 22: 20, 23: 1}.get(step, step)
    revision = 5 if step in (6, 7) else stamp
    tick = 32 if step == 7 else 4 * stamp
    return Query(step, actor, ring, start, WIDTHS[step], shutter, denied,
                 epoch, revision, tick, stamp + 1, flip)


def encode_rows(rows):
    return "".join("\t".join(map(str, row)) + "\n" for row in rows).encode("ascii")


def fixtures(seed, actors):
    rings = world(seed)
    # Interleave stations so the hosts must actually construct a spatial index.
    places = encode_rows((ring * SLOTS + rings[ring][point], point,
                          1 + int.from_bytes(draw(seed, "generation", ring, point)[:2], "big"))
                         for point in range(SLOTS) for ring in range(RINGS))
    cases = [query(seed, s, a) for first in range(0, actors, GROUP)
             for s in range(len(SCENES)) for a in range(first, first + GROUP)]
    requests = encode_rows(vars(q).values() for q in cases)
    return rings, cases, {"world.tsv": places, "requests.tsv": requests}


def expected(rings, q):
    """Map each scene directly to its contractual outcome, never replay engine logic."""
    # The oracle walks spatial positions, not the hosts' slot records or index.
    # It independently computes the two permission cuts as set differences.
    ring = rings[q.ring]
    arc = [ring[(q.start + offset) % SLOTS] for offset in range(q.arc)]
    closed = {slot for section in range(16) if q.shutter & (1 << section)
              for slot in arc[section * 8:section * 8 + 8]}
    private = {slot for group in range(8) if q.denied & (1 << group)
               for slot in range(group, SLOTS, 8)}
    permitted = set(arc) - closed - private
    s = q.step
    valid = s not in REJECT
    # The empty live row, weak glimpse, changed generation and inconsistent
    # readings all have different causes. None may identify an object.
    fresh = permitted if valid and s not in (4, 14, 15) else set()
    bits = sum(1 << slot for slot in fresh)
    mask = bits.to_bytes(32, "little").hex() if fresh else "-"
    side = "right" if q.flip else "left"
    anonymous = {1: (1, "listen", "sound", "unknown", 34),
                 2: (1, "listen", "sound", side, 74),
                 3: (2, "ask", "conflicting_cues", "unknown", 0),
                 4: (1, "reobserve", "glimpse", side, 69),
                 11: (32, "listen", "sound", side, 91),
                 13: (1, "reobserve", "proximity", side, 60)}
    cues, signal_next, reason, direction, power = anonymous.get(s, (0, "abstain", "no_evidence", "unknown", 0))
    signal = (int(valid), signal_next, direction, power, 0)
    result = (signal_next, reason, direction, power)
    if not valid:
        result = ("abstain", REJECT[s], "unknown", 0)
    elif s == 6:
        result = ("reobserve", "last_seen", side, 60)
    elif s == 15:
        result = ("ask", "conflicting_sight", "unknown", 0)
    elif len(fresh) == 1:
        result = ("preview", "fresh_sight", side, 90)
    elif len(fresh) > 1:
        result = ("ask", "multiple_visible", "unknown", 0)
    pulses = len(arc) + (0 if s == 4 else cues) + (s == 15)
    return (s, q.actor, len(arc), len(permitted) + (s == 18), pulses, int(valid), int(valid),
            int(s in (17, 22)), len(fresh), mask, 0, *result, 4 if s == 6 else 0,
            1 if s == 6 else min(8, len(fresh)), cues, *signal)
