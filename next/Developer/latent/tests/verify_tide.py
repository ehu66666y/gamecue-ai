"""Fixed teaching example only. Change or omit these checks for your own data."""

from hashlib import sha256
from itertools import islice

import tide


def require(value, name):
    if not value:
        raise RuntimeError(f"reference check failed: {name}")


def rejects(fn):
    try:
        fn()
    except ValueError:
        return
    raise RuntimeError("invalid input accepted")


def verify_gradients():
    """Check all online parameters against direct MSE with the teacher held fixed."""
    pairs = tuple(islice(tide.examples(), 19))
    w = [[0.1, 0.6, -0.3, 0.8], [0.9, -0.2, 0.1, 0.2]]
    t = [[0.3, 0.5, -0.1, 0.6], [0.4, -0.4, 0.3, 0.1]]
    p = [[0.9, 0.3], [-0.1, 0.7]]
    dw, dp = tide.gradients(w, t, p, *tide.matrices(pairs))

    def loss():
        rows = tide.mul(p, w)
        residuals = [(tide.dot(a, x) - tide.dot(b, y)) / 1024
                     for x, y in pairs for a, b in zip(rows, t)]
        return tide.dot(residuals, residuals) / (2 * len(pairs))

    step = 1e-5
    for param, derivative in ((w, dw), (p, dp)):
        for row, grad in zip(param, derivative, strict=True):
            for i, expected in enumerate(grad):
                old = row[i]
                row[i] = old + step
                hi = loss()
                row[i] = old - step
                lo = loss()
                row[i] = old
                require(abs((hi - lo) / (2 * step) - expected) < 1e-8, "gradient")


def verify(models, results):
    verify_gradients()
    sample = (1024, 0, 1024, 0)
    rejects(lambda: tide.View(0, (sample, None, None, None)))
    rejects(lambda: tide.View(1, (None, None, None, None)))
    rejects(lambda: tide.View(1, ((True, 2, 3, 4), None, None, None)))
    rejects(lambda: tide.View(16, (None,) * 4))
    rejects(lambda: tide.View(1, ((-4097, 0, 0, 0), None, None, None)))
    rejects(lambda: tide.embed(models["learned"].target, (0,) * 4))
    rejects(lambda: tide.Fit((sample, sample), (sample, sample), 1).binary())
    require(sha256(models["learned"].binary()).hexdigest() ==
            "c1e4e85bed48459aeaed22302249f2e74b6e920ec57fc76b9ab2498707ca5a7e", "fit digest")
    expected = {"learned": (44, 249, 3, 0, 19), "persist": (532, 147, 105, 3, 15),
                "ridge": (44, 249, 3, 0, 19), "paired": (44, 249, 3, 0, 14)}
    for name, reference in expected.items():
        r = results[name]
        require((r["threshold"], r["correct"], r["missed"], r["wrong_direction"],
                 r["false_alarms"]) == reference, name)
        require((r["transitions"], r["no_source"], r["no_overlap"], r["normal"],
                 r["visible_events"], r["hidden_events"]) ==
                (1536, 70, 109, 1105, 252, 258), name + " coverage")
