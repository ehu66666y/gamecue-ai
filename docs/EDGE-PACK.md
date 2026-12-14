# GameCue AI 0.8.0 · Edge Study

[简体中文](EDGE-PACK.zh-CN.md) · [License](../LICENSE) · [Credits](../AUTHORS.md)

The deliberately simple teaching scenes illustrate how a game can handle a request. This
supplement separates the AI-authored synthetic prompts from the decisions
and timings recorded by the test programs. The original inputs, outputs,
scoring code and source snapshots travel together. There are no player
sessions, model weights or engine binaries here.

## Recount the observations offline

1. Compare the SHA-256 of `GameCueAI-Edge-Study-0.8.0.zip` with the release
   checksum. Extract the entire ZIP to a new folder. On Windows, a short path
   helps with deeply nested source snapshots.
2. Open a terminal in the folder containing `verify.py`. Use Python 3.11 or
   later. The standard library and a writable temporary directory suffice.

```sh
python -I -B -S verify.py
```

On Windows you can use `py -3 -I -B -S verify.py`. The script checks the digest
of `SHA256SUMS.txt` and every file it lists, then runs the original checkers in
a fresh temporary copy. A final `PASS` means the records passed the checks.
Missed quality targets and regressions remain visible in the output.
For a mismatch, compare the named file against a clean extraction. Editing
line endings changes the hashes. The release checksum covers the entire ZIP,
including the entry point.

These checks score saved decisions and recompute statistics from the stored
clocks. They do not run inference, measure your machine or start a game.
Some original study notes also describe capture procedures that require
the full development checkout and external runtimes.

## Read the last comparisons

[First responses](../benchmarks/digest08/commands-en.svg) · [Comparing policies](../benchmarks/digest08/context-en.svg) · [Frame budgets](../benchmarks/digest08/batches-en.svg)

`python -I -B -S benchmarks/digest08/render.py --check` regenerates all six charts in memory and checks them against the archived versions.

**G · New commands.** On the [same 256 requests](../benchmarks/launch08/PROTOCOL.md),
the direct API scored **218/256** in each host, down from **221/256** on 0.7.
It recognized all **32/32** cancellations but returned previews for **3/112**
requests that called for none. It found the right action and object on
**124/144** requests for a preview. Both the overall and action recall targets
were 95%, with zero false previews. Those three goals were missed.
[Compare the two runs](../benchmarks/results/2026-12-14-launch08/summary.json)
under `conditions → prior` and `conditions → novel`.

**G · What disappears from view?** The [strict API](../benchmarks/absence08/README.md)
scored **201/256** with everything present. Six smaller views reuse each prompt.
In the [112 fixed-target cases](../benchmarks/results/2026-12-14-absence08/summary.json)
where the intended object was removed, one replacement was proposed.
In [case 125](../benchmarks/launch08/G/cases.json) the speaker corrects “tablecloth”
to “blue sheet”. With the sheet absent, both
[Godot](../benchmarks/results/2026-12-14-absence08/godot.json) and
[Unity](../benchmarks/results/2026-12-14-absence08/unity.json) proposed the
tablecloth at `rows[380]`. No action was confirmed. This is a missing observation
at the first request. A change after preview would need a different test.

**T · Scene vocabulary.** The [prespecified hybrid](../benchmarks/context08/PROTOCOL.md)
matched **106/192** reference decisions. Of 120 requests for a preview it
answered 38 correctly and missed 82. The [attribute report](../benchmarks/results/2026-12-14-context08/attribute/report.json)
lists both counts under `all → hybrid`. T uses different prompts and evidence
from G. Keep their scores separate.

**Correction to the T protocol.** The plan says four objects in each world.
The [frozen catalog](../benchmarks/context08/T/worlds.json) actually has
4, 5, 3, 5, 4 and 3 objects in order, 24 in total. The plan remains intact.
The reported results use the recorded worlds and all 192 turns.

**Chimes · Development replay.** The [same 240 speech cases](../benchmarks/chimes08/README.md)
were used during development. Correct decisions rose from 172 to 228 and
wrong previews fell from 56 to zero. There were still 12 misses, including
[four previously correct decisions](../benchmarks/results/2026-12-14-chimes08/replay/summary.json).
The 1,270 interaction checks exercise separate state changes. A stricter test
flags those four regressions and exits with an error on this recording.

```sh
python -I -B benchmarks/chimes08/run.py --check --require-no-regressions
```

## Can a faster second opinion repair a decision?

[Review latency](../benchmarks/providers08/latency-en.svg) · [Protocol and findings](../benchmarks/providers08/README.md) · [Candidate order](../benchmarks/order08/README.md)

On 64 different synthetic requests, HTTP prompt reuse cut the measured all-turn P95 from 1,245 to 504 ms on loopback. Both HTTP runs still proposed 45 wrong previews. In the follow-up, requiring two replies to pick the same object after reordering retained four wrong previews and no correct ones. A faster reviewer still needs a separate quality check.

Try the [offline scorer](../tools/gamecue_review/qualify.py). Run from the extraction root. Exit **1** and `rejected` are expected on these observations. This tests whether the recorded configuration qualifies for shadow testing. The bundle's `verify.py` only tests reproducibility and integrity.

```sh
python -I -B -S tools/gamecue_review/qualify.py benchmarks/providers08/prompts.jsonl benchmarks/providers08/answers.jsonl benchmarks/results/2026-12-14-providers08/observations.jsonl --arm cached --baseline direct
```

## Verify the offline players

[Three editions](../benchmarks/results/2026-12-14-windows08/players.json) · [Full and Fitted Kit](../benchmarks/results/2026-12-14-windows08/specialists.json)

The offline entry point recounts the recorded checks. To compare all five downloaded Windows archives as well, put their original ZIPs in one directory and run `python -I -B -S benchmarks/windows08/check.py --archives path/to/downloads`. It reads sizes and hashes without running the games. The 240 command checks repeat the same teaching cases. Full's direct external script did not report. Its built-in modes and an independent mounted check with the same engine passed.

## Trace a missed cancellation in an earlier recording

F was used for development after its first recording. The example below
refers to that earlier build.

Open [the F references](../benchmarks/confirmation08/F/cases.json) and find
turn 166, “Nah, leave it how it is. No reheating.” Its expected route was
`cancel`. In the [Godot](../benchmarks/results/2026-12-14-confirmation08/novel/godot.json)
and [Unity](../benchmarks/results/2026-12-14-confirmation08/novel/unity.json)
recordings, `rows[165]` has route `none` and `canConfirm` is false. Both hosts
missed the cancellation. The test ends at the proposal stage.

Run one check from the extracted root with
`python -B benchmarks/confirmation08/run.py --check`. In the
[summary](../benchmarks/results/2026-12-14-confirmation08/summary.json),
follow `conditions → novel → hosts → godot → all`. Of the 32 cancellation
requests, 25 were recognized. Of the 112 turns requiring no preview, two
received one. Both hosts saw the same 256 turns. Adding their denominators
would count the same prompts twice.

## Choose a question

| Question | Where to look |
| --- | --- |
| How did the command parser handle different rooms and ambiguous objects? | [D](../benchmarks/panels08/D/README.md), [E](../benchmarks/follow08/E/README.md) and [F](../benchmarks/confirmation08/F/README.md) use different inputs. Compare each panel with its own baseline. Variations reuse prompts. |
| What changed after another model reviewed a proposal? | Start with [R](../benchmarks/panels08/R/README.md) and the [recorded comparison](../benchmarks/results/2026-12-14-advice08/review.svg). [S](../benchmarks/meaning08/PROTOCOL.md) separates semantic, spatial and attribute evidence. The [attribute analysis](../benchmarks/meaning08/ADDENDUM.md) was exploratory. |
| What happened when requests arrived together? | The [busy test](../benchmarks/results/2026-12-14-busy08/protocol.json) exercised 64 cases repeatedly. The [frame study](../benchmarks/frames08/README.md) reports elapsed time by path and actor count, including slow batches. |
| How much work did perception require? | Compare the [original capture](../benchmarks/senses08/README.md) with the [catalog experiment](../benchmarks/senses08/catalog/README.md). The checker restores the recorded sources before scoring. |

Each result describes its own synthetic inputs and recorded build. These
numbers cannot establish how often a request occurs among players, how a
different game performs, or whether a physical robot operates safely.
