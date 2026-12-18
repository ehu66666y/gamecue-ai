"""Deterministic, offline training for a four-channel simulated tide beacon."""

from dataclasses import dataclass
from math import floor, sqrt
from struct import pack

TRAIN, CALIBRATE, HELD = range(32), range(100, 116), range(200, 248)
STEPS, Q, MARGIN = 32, 4096, 25
SIN = (0, 200, 392, 569, 724, 851, 946, 1004, 1024, 1004, 946, 851, 724, 569,
       392, 200, 0, -200, -392, -569, -724, -851, -946, -1004, -1024, -1004,
       -946, -851, -724, -569, -392, -200)


class Stream:
    """Local xorshift32 streams. Visibility never depends on a signal or event."""

    def __init__(self, scene, lane):
        self.state = ((scene + 1) * 0x9e3779b9 + lane * 0x85ebca6b) & 0xffffffff or 1

    def draw(self, n):
        x = self.state
        x ^= (x << 13) & 0xffffffff
        x ^= x >> 17
        self.state = x ^ ((x << 5) & 0xffffffff)
        return self.state * n >> 32


@dataclass(frozen=True)
class View:
    mask: int
    data: tuple  # N, E, S, W. Hidden sectors have no data.

    def __post_init__(self):
        if type(self.mask) is not int or not 0 <= self.mask <= 15 or type(self.data) is not tuple or len(self.data) != 4:
            raise ValueError("invalid sector layout")
        for i, row in enumerate(self.data):
            if not self.mask & (1 << i):
                if row is not None:
                    raise ValueError("hidden sector supplied")
            elif (type(row) is not tuple or len(row) != 4 or
                  any(type(c) is not int or abs(c) > 4096 for c in row)):
                raise ValueError("malformed visible sector")

    def packed(self):
        return tuple(item for row in self.data if row for item in row)


def capture(mask, world):
    return View(mask, tuple(world[i] if mask & (1 << i) else None for i in range(4)))


def sequence(scene, shocks=False, counterfactual=False):
    motion, noise, occlusion, events = (Stream(scene, i) for i in range(4))
    phase = [motion.draw(32) for _ in range(4)]
    for tick in range(STEPS + 1):
        mask = 0 if occlusion.draw(24) == 0 else sum(
            1 << i for i in range(4) if occlusion.draw(4) != 0)
        jump = events.draw(4) if tick and shocks and events.draw(3) == 0 else -1
        world = []
        for i in range(4):
            if tick:
                phase[i] += 4 + motion.draw(3) - 1
            if i == jump:
                phase[i] += (-12, -8, -5, -3, 3, 5, 8, 12)[events.draw(8)]
            a, b = SIN[(phase[i] + 8) % 32], SIN[phase[i] % 32]
            u, v = noise.draw(2501) - 1250, noise.draw(2501) - 1250
            samples = tuple(c + noise.draw(161) - 80 for c in (a + u, b + v, a - u, b - v))
            if counterfactual and not (mask & (1 << i)):
                samples = (4096, -4096, -4096, 4096)
            world.append(samples)
        view = capture(mask, world)
        if tick:
            yield previous, view, jump  # jump belongs to the scorer only
        previous = view


def examples():
    for scene in TRAIN:
        for source, target, _ in sequence(scene):
            for x, y in zip(source.data, target.data):
                if x and y:
                    yield x, y


def dot(a, b):
    # Keep evaluation order fixed even across Python's sum() algorithm change.
    total = 0
    for x, y in zip(a, b, strict=True):
        total += x * y
    return total


def transpose(a):
    return list(zip(*a, strict=True))


def mul(a, b):
    cols = transpose(b)
    return [[dot(row, col) for col in cols] for row in a]


def add(a, b, scale):
    return [[x + scale * y for x, y in zip(row, other, strict=True)]
            for row, other in zip(a, b, strict=True)]


def orthogonal(rows):
    basis = []
    for row in rows:
        for other in basis:
            proj = dot(row, other)
            row = [x - proj * y for x, y in zip(row, other)]
        norm = sqrt(dot(row, row))
        if not norm > 1e-8:
            raise ArithmeticError("encoder lost rank")
        basis.append([x / norm for x in row])
    return basis


def matrices(pairs):
    """Sufficient statistics XX' and YX' normalized by pair count and sensor scale."""
    x, y = map(transpose, zip(*pairs))
    n = len(pairs) * 1024 ** 2
    return tuple([[dot(a, b) / n for b in x] for a in rows] for rows in (x, y))


def gradients(context, teacher, predictor, xx, yx):
    # dL/d(PW) = E[(PWx - Ty)x']. Never differentiate through the teacher.
    gradient = add(mul(mul(predictor, context), xx), mul(teacher, yx), -1.)
    return mul(transpose(predictor), gradient), mul(gradient, transpose(context))


def fit(xx, yx, steps=80):
    """MSE on a future latent with stop-gradient EMA targets and projected SGD."""
    context = teacher = [[1., 0., 0., 0.], [0., 1., 0., 0.]]
    predictor = [[1., 0.], [0., 1.]]
    for _ in range(steps):
        dw, dp = gradients(context, teacher, predictor, xx, yx)
        context = orthogonal(add(context, dw, -0.15))
        predictor = add(predictor, dp, -0.25)
        teacher = add(teacher, add(context, teacher, -1.), 0.1)
    return mul(predictor, context), teacher  # fuse PW for deployment


def ridge(xx, yx):
    """Ordinary linear one-step forecast with a 0.01 ridge."""
    width = len(xx)
    rows = [[x + 0.01 * (i == j) for j, x in enumerate(row)] + list(col)
            for i, (row, col) in enumerate(zip(xx, transpose(yx)))]
    for i in range(width):
        rows[i] = [x / rows[i][i] for x in rows[i]]
        for j in range(width):
            if i != j:
                rows[j] = [x - rows[j][i] * y for x, y in zip(rows[j], rows[i])]
    return transpose([row[width:] for row in rows])


def quantize(rows):
    return tuple(tuple(round(x * Q) for x in row) for row in rows)


def embed(matrix, sample):
    vec = tuple(dot(row, sample) >> 9 for row in matrix)
    if not any(vec):
        raise ValueError("zero embedding")
    return vec


def deviation(a, b):
    cosine = dot(a, b) / sqrt(dot(a, a) * dot(b, b))
    return max(0, min(2000, floor(1000 * (1 - cosine) + 0.5)))


@dataclass(frozen=True)
class Fit:
    prediction: tuple
    target: tuple
    threshold: int

    def scores(self, source, observed):
        return sorted(((deviation(embed(self.prediction, x), embed(self.target, y)), i + 1)
                       for i, (x, y) in enumerate(zip(source.data, observed.data)) if x and y),
                      reverse=True)

    def resolve(self, source, observed):
        if not source.mask:
            return "none", "no_source", 0, -1
        scores = self.scores(source, observed)
        if not scores:
            return "ask", "unseen" if observed.mask else "lost", 0, -1
        score, direction = scores[0]
        if score >= self.threshold:
            if len(scores) > 1 and score - scores[1][0] < MARGIN:
                return "ask", "ambiguous", 0, score
            return "look", "changed", direction, score
        if source.mask & ~observed.mask:
            return "ask", "partial", 0, score
        return "wait", "matched", 0, score

    def binary(self):
        if (len(self.prediction) != 2 or len(self.target) != 2 or
                any(len(row) != 4 for row in self.prediction + self.target)):
            raise ValueError("expected two 2 by 4 projections")
        weights = [c for row in self.prediction + self.target for c in row]
        if not (type(self.threshold) is int and 1 <= self.threshold <= 2000 and
                all(type(c) is int and abs(c) <= 8192 for c in weights)):
            raise ValueError("fit outside export bounds")
        for matrix in (self.prediction, self.target):
            a, b = matrix
            if dot(a, a) * dot(b, b) - dot(a, b)**2 < Q**4 // 16:
                raise ValueError("near-singular representation")
        payload = pack("<4sH16h", b"TID1", self.threshold, *weights)
        return payload + pack("<I", checksum(payload))


def checksum(payload):
    value = 2166136261
    for byte in payload:
        value = ((value ^ byte) * 16777619) & 0xffffffff
    return value


def calibrated(prediction, teacher):
    model = Fit(quantize(prediction), quantize(teacher), 0)
    peaks = sorted(scores[0][0] for scene in CALIBRATE for x, y, _ in sequence(scene)
                   if (scores := model.scores(x, y)))
    # Strictly above the nearest-rank 99th percentile of normal comparable sweeps.
    threshold = peaks[(99 * len(peaks) - 1) // 100] + 1
    if not 1 <= threshold <= 2000:
        raise ValueError("no viable operating threshold")
    return Fit(model.prediction, model.target, threshold)


def train():
    pairs = tuple(examples())
    xx, yx = matrices(pairs)
    prediction, teacher = fit(xx, yx)
    # Independent comparator with the sensor pairing known a priori. No teacher.
    avg = [[0.5, 0., 0.5, 0.], [0., 0.5, 0., 0.5]]
    reduced = [mul(mul(avg, matrix), transpose(avg)) for matrix in (xx, yx)]
    models = {"learned": calibrated(prediction, teacher),
              "persist": calibrated(teacher, teacher),
              "ridge": calibrated(mul(teacher, ridge(xx, yx)), teacher),
              "paired": calibrated(mul(ridge(*reduced), avg), avg)}
    return models, len(pairs)


def evaluate(model):
    counts = dict(transitions=0, no_source=0, no_overlap=0, hidden_events=0, normal=0,
                  false_alarms=0, visible_events=0, correct=0, wrong_direction=0,
                  missed=0, ask=0, wait=0, look=0)
    for scene in HELD:
        for source, observed, event in sequence(scene, shocks=True):
            counts["transitions"] += 1
            overlap = source.mask & observed.mask
            visible_event = event >= 0 and overlap & (1 << event)
            if event >= 0 and not visible_event:
                counts["hidden_events"] += 1
            if not source.mask:
                counts["no_source"] += 1
                continue
            response, _, direction, _ = model.resolve(source, observed)
            counts[response] += 1
            if not overlap:
                counts["no_overlap"] += 1
            elif visible_event:
                counts["visible_events"] += 1
                if direction == event + 1:
                    counts["correct"] += 1
                else:
                    counts["missed"] += 1
                    counts["wrong_direction"] += int(direction != 0)
            else:
                counts["normal"] += 1
                counts["false_alarms"] += int(direction != 0)
    return counts
