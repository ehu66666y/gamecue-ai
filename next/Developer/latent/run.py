"""Train, test and optionally export a fresh local TideProbe model."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))  # also works with python -I -B -S
import tide


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def diagnostics(models, pairs):
    """Probe collapse and evaluate a frozen final target on training inputs only."""
    learned = models["learned"]
    x = [tide.embed(learned.target, a) for a, _ in pairs]
    y = [tide.embed(learned.target, b) for _, b in pairs]
    a, b = tide.transpose(y)
    n = len(y)
    aa = n * tide.dot(a, a) - sum(a)**2
    bb = n * tide.dot(b, b) - sum(b)**2
    ab = n * tide.dot(a, b) - sum(a) * sum(b)
    determinant = aa * bb - ab**2
    check(min(aa, bb) > n*n * 1000**2 and determinant > aa * bb // 2,
          "target lost variance or rank")
    predicted = [tide.embed(learned.prediction, src) for src, _ in pairs]
    trained_error = sum(map(tide.deviation, predicted, y))
    copy_error = sum(map(tide.deviation, x, y))
    check(trained_error < copy_error, "predictor failed to improve on copying during training")
    # Recompute the unrolled fit to check that both branches moved and retained lag.
    xx, yx = tide.matrices(pairs)
    p0, t0 = tide.fit(xx, yx, steps=0)
    p1, t1 = tide.fit(xx, yx, steps=1)
    check(p1 != p0 and t1 != t0 and t1 != p1, "training branches did not move")
    check(learned.target != tide.quantize(t0) and learned.prediction != learned.target,
          "training did not change exported rows")
    return dict(train_mean_deviation=round(trained_error / n, 3),
                copy_mean_deviation=round(copy_error / n, 3),
                target_correlation_squared=round(ab**2 / (aa * bb), 6))


def isolation(model):
    splits = [set(s) for s in (tide.TRAIN, tide.CALIBRATE, tide.HELD)]
    check(len(set.union(*splits)) == sum(map(len, splits)), "scene split overlap")
    hidden = interventions = 0
    for scene in tide.HELD:
        before_event = True
        for normal, altered, clean in zip(tide.sequence(scene, True),
                                          tide.sequence(scene, True, True),
                                          tide.sequence(scene), strict=True):
            x, y, event = normal
            check(normal == altered and model.resolve(x, y) == model.resolve(*altered[:2]),
                  "a change hidden by occlusion altered a visible result")
            hidden += 4 - y.mask.bit_count()
            if before_event and event >= 0:
                before_event = False
                if x.mask & y.mask & (1 << event):
                    check(x == clean[0] and y != clean[1], "a future change affected its source")
                    a = tide.embed(model.prediction, x.data[event])
                    b = tide.embed(model.prediction, clean[0].data[event])
                    check(a == b, "future leakage")
                    interventions += 1
    check(min(hidden, interventions) > 0, "counterfactual probes were vacuous")
    return dict(hidden_replacements=hidden, visible_interventions=interventions)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--export", type=Path, help="write the selected fit to a NEW binary file")
    parser.add_argument("--model", choices=("learned", "persist", "ridge", "paired"), default="learned",
                        help="which fit to export and fingerprint (default: learned)")
    parser.add_argument("--verify", action="store_true", help="also check the original simulation reference")
    parser.add_argument("--forecast", type=Path, default=ROOT.parent / "forecast" / "runtime",
                        help="trusted ObservationForecast runtime directory")
    parser.add_argument("--dotnet", type=Path, help="trusted .NET 10 executable path")
    parser.add_argument("--godot", type=Path, help="trusted Godot 4.8 console executable path")
    parser.add_argument("--scratch", type=Path, help="parent for a temporary replay directory")
    args = parser.parse_args()
    models, size = tide.train()
    check(tide.train() == (models, size), "training is not deterministic")
    fit = models[args.model].binary()
    results = {}
    for name, model in models.items():
        model.binary()
        counts = tide.evaluate(model)
        check(counts["correct"] + counts["missed"] == counts["visible_events"] and
              counts["no_source"] + counts["no_overlap"] + counts["visible_events"] +
              counts["normal"] == counts["transitions"], "inconsistent evaluation")
        results[name] = dict(threshold=model.threshold, **counts)
    report = dict(training_pairs=size, held_scenes=len(tide.HELD), model=args.model, bytes=len(fit),
                  sha256=hashlib.sha256(fit).hexdigest(), results=results,
                  checks={**diagnostics(models, tuple(tide.examples())), **isolation(models["learned"])})
    if args.verify:
        sys.path.insert(0, str(ROOT / "tests"))
        from verify_tide import verify
        verify(models, results)
        report["reference_verified"] = True
    if args.dotnet or args.godot:
        from replay import run_hosts
        report["runtime_checks"] = run_hosts(args, models)
    if args.export:
        with args.export.open("xb") as output:
            output.write(fit)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError) as exc:
        sys.exit(f"TideProbe: {exc}")
