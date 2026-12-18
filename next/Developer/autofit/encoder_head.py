"""Deterministic Fit int8 heads. The training, calibration and replay inputs stay separate."""
from __future__ import annotations

import math


def _dot(x, y):
    return math.fsum(a * b for a, b in zip(x, y, strict=True))


def _ridge(features, labels, classes):
    """Weighted ridge regression using the dual Cholesky solve from Edge Fit."""
    n = len(labels)
    if not 1 <= n <= 512 or set(labels) != set(range(classes)):
        raise ValueError("uncovered-class")
    penalties = [0.1 * labels.count(i) * classes / n for i in range(classes)]
    lower = []
    for i, x in enumerate(features):
        # The constant feature fits the intercept. Larger classes have a larger penalty.
        line = []
        for j, previous in enumerate(lower):
            residual = 1 + _dot(x, features[j]) - _dot(line, previous[:-1])
            line.append(residual / previous[-1])
        line.append(math.sqrt(1 + _dot(x, x) + penalties[labels[i]] - _dot(line, line)))
        lower.append(line)

    weights, scales, biases = [], [], []
    for label in range(classes):
        alpha = []
        for y, line in zip(labels, lower, strict=True):
            alpha.append((int(label == y) - _dot(alpha, line[:-1])) / line[-1])
        for i in reversed(range(n)):
            tail = math.fsum(lower[j][i] * alpha[j] for j in range(i + 1, n))
            alpha[i] = (alpha[i] - tail) / lower[i][i]
        row = [_dot(column, alpha) for column in zip(*features, strict=True)]
        scale = max(1e-9, max(map(abs, row))) / 127
        weights.append([round(value / scale) for value in row])
        # Fold the fixed logit multiplier into the Fit scales for identical host math.
        scales.append(4 * scale)
        biases.append(4 * math.fsum(alpha))
    return {"weights": weights, "scale": scales, "bias": biases}


def train(features, labels, classes):
    if classes == 2:
        # One real alternative to the fallback. Do not duplicate the binary
        # vote as a gate or invent a second target to satisfy a ranker.
        return {"direct": _ridge(features, labels, 2)}
    positive = [i for i, label in enumerate(labels) if label]
    return {
        "direct": _ridge(features, labels, classes),
        "gate": _ridge(features, [int(label > 0) for label in labels], 2),
        "target": _ridge([features[i] for i in positive], [labels[i] - 1 for i in positive],
                         classes - 1),
    }


def validate(heads, classes, width):
    expected = (("direct", classes),)
    if classes == 2:
        if set(heads) != {"direct"}:
            raise ValueError("head-shape")
    else:
        expected += (("gate", 2), ("target", classes - 1))
    for name, count in expected:
        h = heads[name]
        if any(len(h[k]) != count for k in ("weights", "scale", "bias")):
            raise ValueError("head-shape")
        for row, scale, bias in zip(h["weights"], h["scale"], h["bias"], strict=True):
            if (len(row) != width or any(type(w) is not int or not -127 <= w <= 127 for w in row)
                    or type(scale) is not float or not math.isfinite(scale) or scale <= 0
                    or type(bias) is not float or not math.isfinite(bias)):
                raise ValueError("invalid-head")


def _top(head, vector):
    logits = [_dot(row, vector) * scale + bias for row, scale, bias in
              zip(head["weights"], head["scale"], head["bias"], strict=True)]
    first, second = sorted(range(len(logits)), key=logits.__getitem__, reverse=True)[:2]
    return first, logits[first] - logits[second]


def signal(heads, vector):
    choice, gap = _top(heads["direct"], vector)
    if len(heads["direct"]["weights"]) == 2:
        return choice, gap, False
    active, strength = _top(heads["gate"], vector)
    target, separation = _top(heads["target"], vector)
    agrees = bool(active and target + 1 == choice and min(strength, separation) >= 0.1)
    return choice, gap, agrees


def decide(scores, margin, policy):
    """Match single-encoder GameCueAI.specialize(mode='auto'). Index zero is the fallback."""
    if scores is None:  # Halt and block rules have priority over all model decisions.
        return 0
    label, gap, endorsed = scores
    if label and gap < max(1.25, margin * 2):
        needed = "confirm" if gap >= margin else "recover"
        if policy in ("both", needed) and gap >= 0.1:
            return label if endorsed else 0
    return label if gap >= margin else 0


def metrics(pairs):
    n = wrong = active = 0
    for chosen, expected in pairs:
        n += 1
        if chosen != expected:
            wrong += 1
            active += int(chosen != 0)
    return {"n": n, "wrong": wrong, "wrongActive": active, "loss": wrong + 4 * active}


def calibrate(heads, kind, examples):
    samples = [(None if blocked else signal(heads, vector), y)
               for vector, y, blocked in examples]
    # The Godot client forbids promoting a lone weak movement vote. Keep that rule here.
    policies = ("direct", "confirm") if kind == "control" else ("direct", "confirm", "recover", "both")
    if len(heads["direct"]["weights"]) == 2:
        if kind != "control":
            raise ValueError("binary-control-only")
        policies = ("direct",)
    trials = []
    for policy in policies:
        for margin in (0.3, 0.1, 0.6, 1.0, 1.5, 2.0, 3.0, 4.0, 1e9):
            score = metrics((decide(s, margin, policy), y) for s, y in samples)
            trials.append({"margin": margin, "policy": policy, **score})
    return min(trials, key=lambda t: (t["loss"], t["wrongActive"]))
