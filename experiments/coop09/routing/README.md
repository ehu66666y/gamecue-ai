# How an utterance becomes a checkable suggestion

[简体中文](README.zh-CN.md) · [Try your own project](../kit/README.md) · [Fresh prompts](#why-three-studies) · [First request cost](../kit/startup/README.md)

“Label the spool rack.” Only a spool remains on the desk. A partial name match could pick the wrong thing. The reader estimates what the speaker meant. The host decides which objects the actor can currently use. **This experiment runs locally without an LLM.** The stable SDK has a separate [optional model reviewer](../../../skills/gamecue-review/SKILL.md). Its costs and quality are outside these measurements.

## What the host supplies

1. Keep the frame local to one actor. Supply only observable items and permitted verbs. Mark mentions of actors, verbs and current objects by role. Preserve negation, questions, corrections, references and any outstanding offer. Leave unobserved targets and unavailable geometry out of the choice.
2. The [fitter](fit.py) extracts short sequences from the marked text. The first linear classifier sees 1,792 rows from A–G. The second also sees 782 variations with an object removed. One shared feature table and two independently scaled int8 weight sets occupy **149,022 bytes**. These classifiers share training data, so both can be wrong together. They estimate speech acts without generating dialogue or learning a map's item IDs.
3. The [reader](SpeechReader.cs) starts with the host's proposal. It considers both scores, refusals, reported speech, overlapping aliases and pending offers. An unambiguous request can sometimes get one more read. A preview still needs a host receipt for a specific target. The [later intent rules](../intent/choose.cs.inc) and [public name checks](../reference/scope.py) are assembled when you [build the kit](../kit/build.py). Copying this directory alone would omit both later changes.
4. The optional public vocabulary only vetoes proposals. It contains no coordinates, permissions or object IDs. Names can reveal undiscovered content, so include only what the actor may already know. A conservative check can withhold a valid correction such as “skip A, choose B” if A has gone.
5. Treat `cancel` as an immediate interruption and give the player an independent engine stop. Ask again on `clarify`. Return `none` to the dialogue layer. Show a `preview` before seeking consent. Confirm against a fresh observation and check permissions, generation and cancellation again at settlement.

## Why three studies

Each round used four new fictional worlds and 256 English and Chinese prompts. Source and input commitments precede predictions, which precede the two AI keys. Removing one of six items at a time gives 1,792 reads per host. These variations check changing views, without adding independent utterances. The table uses the author's key and one host per count. Each row compares the v0.8 default with that round's candidate.

| New set and candidate | Exact /256 | Correct actions /144 | Stops /32 | Unwanted previews /112 | Substitutions after named target vanished /112 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [H · two classifiers](holdout/README.md) | 219 → 224 | 126 → 129 | 31 → 31 | 4 → 5 | 3 → 0 |
| [I · context and spatial references](../intent/holdout/README.md) | 213 → 222 | 117 → 125 | 28 → 28 | 5 → 3 | 20 → 13 |
| [J · interruptions, collisions and public names](../reference/holdout/README.md) | 221 → 233 | 124 → 127 | 29 → 32 | 1 → 1 | 14 → 0 |

H informed I. H and I informed J. Pooling the three scores would misrepresent the final reader. On J, **127 of 129** previews were right, while only **127 of 144** requested actions got the right preview. Exact routing, verb and target over all 256 prompts reached **91.0%**, 11 answers short of the 244 required. There were two premature cancellations and one wrong object. Read the [misses](../reference/holdout/misses.csv) and run a separate study on your own worlds.

## Did the index help?

The [first index](checks/lanes/README.md) skips alternatives that lack a necessary literal. We checked 144 expressions against the original semantics of each runtime. Cross-language boundaries can still differ. The [second index](../intent/accelerate.py) only filters whole-line Boolean tests. A hit still runs the original expression. Each process read 17,099 entries across A–G, disclosed H and 2,891 development controls. All six output fields agreed across four processes per runtime in the order all, indexed, indexed, all.

| A–G primary P95 in microseconds | All, both trials | Indexed, both trials |
| --- | ---: | ---: |
| .NET 10 | 265.5 / 217.0 | 284.0 / 186.2 |
| Godot 4.8 | 798 / 843 | 637 / 612 |
| Unity Mono | 473.5 / 416.2 | 409.2 / 348.7 |

[Timings and hashes](../intent/equality.json) show gains on both runs in Godot and Mono. The .NET results went in opposite directions. An earlier attempt stopped on a temporary file name collision. All trials were repeated after the fix. Intent passed the [development controls](../intent/controls.json) on all three hosts and still missed 34 new I prompts.

## Reproduce from the repository root

Use CPython 3.11.9. Live runs also need [the SDK and engine paths](../CHECKS.md). The four commands check saved evidence, rebuild the classifier, replay on three Windows runtimes and enforce the archived J release criteria respectively.

```powershell
$lab = "experiments/coop09"
python -I -B -S "$lab/verify_reader.py"
python -I -B -S "$lab/verify_reader.py" --refit
python -I -B -S "$lab/verify_reader.py" --live --engine $engine --editor $editor
python -I -B -S "$lab/verify_reader.py" --require-qualification
```

The first three can verify reproducibility. The final command currently returns **2**. J missed at least one criterion on every runtime and Godot exceeded 1 ms at P95. New timing does not replace the historical clocks. Use new output directories to repeat the development comparisons.

```powershell
python -I -B -S "$lab/routing/fit.py"
python -I -B -S "$lab/intent/contrast.py" --compare --engine $engine --editor $editor --out .artifacts/my-controls
python -I -B -S "$lab/intent/equivalence.py" --engine $engine --editor $editor --out .artifacts/my-index
```
