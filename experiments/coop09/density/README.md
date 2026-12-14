# Which objects should a reader see in a room of 128?

[简体中文](README.zh-CN.md) · [Lab](../README.md) · [Original prompts and known misses](../reference/holdout/README.md) · [Bring a scene](../kit/README.md)

**Have the host establish the active tool, then keep every object that tool can use.** Taking the first six entries reduced correct previews from 127 to five. Selecting six by actual tool permissions preserved every decision. The small game teaches the integration. This study separately measures the cost of larger inputs in three runtimes.

![Godot answered 233 prompts correctly in the full and scoped views and 109 with truncation. Full-view P95 was 4.442 ms and scoped P95 was 0.833 ms.](tools.svg)

## Other tools in the same room

Each condition has 256 original prompts and 1,536 single-item removals. Mix 122 additional items for another inspection tool into each list by the hash of the item ID. Add similar serial aliases and expand the public vocabulary to 4,096 entries. A removal leaves one fewer object. The scoped view uses **tool permissions established before the prompt**. It never selects on text, expected answers or the requested ID. Only disclose names the actor may know.

| View | Exact /256 | Right actions /144 | Unwanted /112 | Wrong action /144 | Changed choices /1,792 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original six | 233 | 127 | 1 | 1 | 0 |
| All 128 | 233 | 127 | 1 | 1 | 0 |
| Reverse list | 233 | 127 | 1 | 1 | 0 |
| First six | 109 | 5 | 1 | 4 | 842 |
| By tool scope | 233 | 127 | 1 | 1 | 0 |

Each runtime is compared to its own frozen J answers. All, reversed and scoped views preserve all six fields, including the original mistakes. Route, verb and target agree across runtimes. No confirmation or effect occurred. The first-six control recognized all 32 stops but missed most requested actions. Report both costs when evaluating abstention.

| Ask P95 over the original 256, ms | Original | All | Reversed | First six | Scoped |
| --- | ---: | ---: | ---: | ---: | ---: |
| .NET 10 | 0.275 | 0.449 | 0.572 | 0.231 | 0.328 |
| Godot 4.8 | 0.876 | 4.442 | 5.795 | 0.475 | 0.833 |
| Unity Mono | 0.398 | 0.916 | 0.658 | 0.392 | 0.452 |

**Large vocabularies cost time up front.** Each of 28 views deliberately built an independent glossary. Godot setup took 12.4 ms total for the original views, 668.7 ms for all items and 631.5 ms when scoped. Construct static vocabulary at loading time. Share it only within identical disclosure scopes, keeping actor sessions and previews separate. Ask timing excludes setup, optional rehearsal, compilation, JSON, host projection, rendering, external inference and sensors. One run in fixed order per condition leaves scheduling noise in the numbers.

[Protocol](PROTOCOL.md) · [Raw clocks and deltas from J](raw.json) · [Summary](summary.json)

## All extra items compete for the same verbs

Grant all 122 additional items every verb in the active tool. The original six keep their respective restrictions. Each of four scenes now has 128 items. Replay the 256 original prompts and reverse the order to check iteration bias.

- Across 112 named, offered and corrected actions, both original and expanded scenes had **100 correct, 12 withheld and zero wrong previews**. All 32 stops were recognized. Row 245 remained the one unwanted preview among 112 non-action turns.
- The changed geometry turned 14 spatial previews into clarifications. We omit overall accuracy against the old spatial key. Reversing the lists changed no route, verb or ID.
- Replace six fillers with twins of the six original items. They have identical aliases, geometry, verbs and generation, differing only in private instance ID. Both orders in every runtime issued **zero previews and 168 clarifications**, with 32 stops identified. This only establishes that the reader did not arbitrarily pick a twin in this fixture.
- First-response P95 with eligible rivals reached **0.489 ms** in .NET, **4.267 ms** in Godot and **0.673 ms** in Unity Mono. When every item is legitimately in play, truncation risks losing the target. Let the user narrow the tool explicitly, or schedule the query separately and recheck the observation revision on return.

[Second protocol](RIVALS.md) · [Raw records](rivals.raw.json) · [Per-runtime results](rivals.summary.json)

## Reproduction

The two runs contain 26,880 and 3,840 reads. **Both reuse disclosed J. Neither adds independent language samples.** Every preview must refer to an eligible item in the current view. Only previews may carry a confirmable receipt. Delta rows reconstruct all six fields against each host's original J record and are checked against the complete decision hash. After acquisition the first audit caught a shared Mono label inside the .NET output. Both tables use the corrected probe and fresh measurements. Use [CHECKS.md](../CHECKS.md) for paths. From the repository root the first three commands verify saved evidence. The last two rebuild the kit and remeasure on Windows.

```powershell
$d = "experiments/coop09/density"
python -I -S -B "$d/compare.py" --check
python -I -S -B "$d/rivals.py" --check
python -I -S -B "$d/chart.py" --check
python -I -S -B "$d/compare.py" --engine $engine --editor $editor --out .artifacts/new-dense
python -I -S -B "$d/rivals.py" --engine $engine --editor $editor --out .artifacts/new-rivals
```

All scenes are synthetic. Density, naming and permissions are separate concerns. Repeat with your own levels, real player language, frame timing and target devices.
