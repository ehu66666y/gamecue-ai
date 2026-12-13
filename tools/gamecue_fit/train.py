"""Frozen encoders, three compact supervised heads per task. PyTorch is build-time only."""
import math


def linear(x, y, classes, device):
    import torch
    features = torch.tensor(x, device=device, dtype=torch.float32)
    labels = torch.tensor(y, device=device)
    mean = features.mean(0)
    features = features - mean
    # Full batch, balanced classes, deterministic initialization. Keep the intercept
    # after centering so the runtime needs only one normalized embedding.
    w = torch.zeros((classes, features.size(1)), device=device, requires_grad=True)
    b = torch.zeros(classes, device=device, requires_grad=True)
    optimizer = torch.optim.AdamW([w, b], lr=0.055, weight_decay=0.015)
    counts = torch.bincount(labels, minlength=classes)
    if not counts.all():
        raise ValueError("A label has no training examples.")
    weights = len(y) / (classes * counts)
    curve = []
    for step in range(80):
        optimizer.zero_grad(set_to_none=True)
        loss = torch.nn.functional.cross_entropy(features @ w.T + b, labels, weight=weights)
        if step in (0, 19, 39, 59, 79):
            curve.append(round(loss.item(), 6))
        loss.backward()
        optimizer.step()
    if not math.isfinite(curve[-1]):
        raise ValueError("Training diverged.")
    scales = w.abs().amax(dim=1).clamp(min=1e-9) / 127
    rows = (w / scales[:, None]).round().clamp(-127, 127).to(torch.int8)
    return {"weights": rows.tolist(), "scale": scales.tolist(), "bias": (b - w @ mean).tolist()}, curve


def normalized(row):
    size = math.sqrt(sum(v * v for v in row))
    if not math.isfinite(size) or size <= 0 or not 1 <= len(row) <= 2048:
        raise ValueError("Invalid embedding.")
    return [v / size for v in row]


def train(rows, keys, device):
    x = [row[0] for row in rows]
    y = [keys.index(row[1]) for row in rows]
    positive = [i for i, label in enumerate(y) if label]
    heads, curves = {}, {}
    heads["direct"], curves["direct"] = linear(x, y, len(keys), device)
    heads["gate"], curves["gate"] = linear(x, [int(v > 0) for v in y], 2, device)
    heads["target"], curves["target"] = linear([x[i] for i in positive],
                                             [y[i]-1 for i in positive], len(keys)-1, device)
    return heads, curves


def top(head, vector):
    scores = [sum(v * w for v, w in zip(vector, weights, strict=True)) * scale + bias
              for weights, scale, bias in zip(head["weights"], head["scale"], head["bias"], strict=True)]
    rank = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
    return rank[0], scores[rank[0]] - scores[rank[1]]


def metrics(rows, fallback):
    errors = [(truth, got) for truth, got in rows if truth != got]
    false = sum(got != fallback for truth, got in errors)
    return {"n": len(rows), "wrong": len(errors), "wrongActive": false,
            "missed": len(errors) - false, "errorRate": round(len(errors) / len(rows), 5)}


def score(result):
    return (result["wrong"] + 4 * result["wrongActive"], result["wrongActive"])


def calibrate(heads, keys, validation):
    # Tune only on the exported int8 head and validation data. No test examples here.
    candidates = []
    predictions = [(truth, *top(heads["direct"], x)) for x, truth in validation]
    for margin in (0.1, 0.3, 0.6, 1.0, 1.5, 2.0):
        result = metrics([(truth, keys[label if gap >= margin else 0])
                          for truth, label, gap in predictions], keys[0])
        candidates.append((score(result), margin, result))
    _, margin, result = min(candidates)
    # The independent gate and target heads can veto a low-margin hit or recover
    # a rejected candidate. Only enable a change that helped on validation cases.
    decisions = []
    for (x, _), (truth, label, gap) in zip(validation, predictions, strict=True):
        gate, strength = top(heads["gate"], x)
        target, separation = top(heads["target"], x)
        corroborated = gate == 1 and target + 1 == label and min(strength, separation) >= 0.1
        decisions.append((truth, label, gap, corroborated))
    best = score(result)
    policy = "direct"
    for mode in ("confirm", "recover", "both"):
        amended = []
        for truth, label, gap, endorsed in decisions:
            active = gap >= margin
            if gap < max(1.25, 2 * margin):
                if active and mode in ("confirm", "both"):
                    active = endorsed
                elif not active and mode in ("recover", "both"):
                    active = endorsed and gap >= 0.1
            amended.append((truth, keys[label if active else 0]))
        tested = metrics(amended, keys[0])
        if tested["wrongActive"] <= result["wrongActive"] and score(tested) < best:
            best, policy = score(tested), mode
    return {"margin": margin, "policy": policy, **result}
