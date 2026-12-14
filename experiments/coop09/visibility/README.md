# Packing loft · 3D visibility and consent

[简体中文](README.zh-CN.md) · [Two-person lesson](../glasshouse/README.md) · [Shared claims](../claims/README.md)

Two packers face the same apple and pear bins. One can see an apple that the other's shutter hides. Can a stray sighting from the first packer authorize the second to pick it? Can an approved pick finish after a shutter closes, a bin moves or a player stops the action?

Glasshouse keeps the lesson small. This separate headless check puts **8, 64 and 256 simulated observers** through those decisions in a shared Godot 3D physics world, one population per process.

## Run from the repository root

Use Python 3.10+ and an existing Godot 4.8 console build.

```powershell
$engine = "C:\Godot\Godot_v4.8-stable_win64_console.exe"
python experiments/coop09/visibility/runner.py --engine $engine
```

Require exit 0 and three `PASS` lines. The runner stages local scripts in a temporary project. It replaces `.artifacts/coop09-visibility/summary.json` after all requested checks pass. This includes per-case counts, the engine version and SHA-256 digests of the inputs and checked traces. The disposable traces contain no receipt tokens.

Append `--controls` to test the checks themselves. Five temporary copies each introduce one fault. The wrong collision mask, a smaller shutter, skipped approval, a missed stop and a missing height check must each fail for the expected reason. These extra runs are excluded from the counts.

## Checked results

Godot 4.8 stable (`6b1d9928d`), GodotPhysics3D. Counts cover 15 rounds per population. A start holds a claim. A write marks the bin after final checks.

| Observers | Samples | Rays | Blocked | Previews | Starts | Writes |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 360 | 801 | 78 | 103 | 77 | 28 |
| 64 | 2,880 | 6,422 | 605 | 827 | 624 | 230 |
| 256 | 11,520 | 25,686 | 2,414 | 3,308 | 2,488 | 926 |

At 256 observers, the first round held 256 claims simultaneously. In the `mirror` round all 256 bins changed height while preserving distance, alignment and horizontal offset. The public rows still matched. The host caught all 256 moves by checking the actual positions, and none of those picks wrote a mark.

## What counts as a pass

* Each bay has two eye markers, two bin markers and two real box shutters. Stacks vary in height, depth or both. A second pane across each sight line occupies a different collision layer. A bad mask breaks the test.
* [The host](loft.gd) samples at most eight observers per physics step. Each gets up to two masked rays and one extra ray in the guard. The host waits a physics step after moving a shutter. At 256 observers one pass takes 32 sampling steps plus the transform step. All actors stay registered.
* The command reader sees an actor's own permitted frame. The harness asks `pick apple` or `pick pear`, simulates approval of that exact preview, resolves equal bids and checks the same actor, object generation, position and permission before marking a bin. The marker records the winning seat. Replaying settlement cannot write twice.
* [The auditor](runner.py) clips the sight segment against the shutter with exact fractions. The ray spans four metres on X. A quarter-metre shutter halfway across occupies the interval from 15/32 to 17/32 of that span. Both the Y and Z bounds must hold at the same point in that interval. The auditor checks every ordered sample, item set, preview, offer, start, callback, final owner and outstanding claim count.

The rounds cover separate picks, two ties with rotating winners, sight blocked or permission absent with a misrouted peer sighting, omitted approval, shutters closing before or after confirmation, interruption, two kinds of same-generation motion, replacement under the same ID, lost write permission, a sliding shutter sweep and recovery. During the sweep a change to **either** visible item invalidates the old view, even when the requested bin stays clear.

## Scope

The two candidates per bay are supplied by the game. The test covers point-to-point physics visibility and local command handling through the experimental claim room. It does not exercise world-wide discovery, rendered vision, general language understanding, navigation, networking or physical equipment. Fixed simulation steps make the schedule repeatable. Counts give no frame-rate or latency guarantee.
