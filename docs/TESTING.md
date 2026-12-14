# Testing GameCue AI

[简体中文](TESTING.zh-CN.md) · [Project](../README.md) · [Verification by build](VERIFICATION.md) · [Raw recordings](../benchmarks/results/)

A companion can pick the right umbrella, fail to notice a cancellation and still leave the inventory untouched. Test **what it understood**, **what the game allowed** and **how long the player waited** separately.

| Your question | Start here |
| --- | --- |
| How do observation loss, reviewer mistakes and dense scenes affect 0.8? | [0.8 studies](#edge) · [Test your own reviewer](REVIEW-QUALIFY.md) |
| Can I reproduce a published number without installing an engine? | [Audit the recordings and charts](#audit) |
| What changed in Rain House? | [Read the metrics](#metrics) · [Rounds A–H](#studies) · [Focus](#focus) |
| Does the command reader handle a different game's vocabulary? | [Transfer A, B and C](#transfer) · [Shared command tests](#command-tests) |
| Can I replay my own requests locally? | [Godot 4.8 and .NET 10](#local-replay) |
| What happens when eight actors want the same object? | [Scale and frame budgets](#scale) |
| Where are the ferry, cabin, cache, crowd and browser tests? | [0.3 through 0.6.1](#history) |
| Does my build work on its own? | [SDK, fitting, engines and packages](#lab) · [Record a new run](#capture) |
| How do I test my own application? | [Acceptance design](#acceptance) · [Advisory use in simulation](#advisory) |

<a id="edge"></a>

## 0.8 · From a teaching scene to an unfamiliar world

**The games in this repository deliberately teach one interaction at a time.** In Rain Shelter you and Mei see different things. A real project may have hundreds of observers, temporary occlusion, old replies, unrelated conversations and repeated labels. A tutorial can explain the API. Evaluate these risks separately before changing what an actor can do.

Download [Edge Study](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Edge-Study-0.8.0.zip), check the release digest, extract the whole ZIP and run `python -I -B -S verify.py` at its root with Python 3.11+. The [guide](EDGE-PACK.md) walks through the raw entries. All 19 checks work offline, including a [separate verification of the five Windows archives](EDGE-PACK.md). The regular Benchmarks ZIP carries historical studies. To build Edge Study from a checkout run `python -B scripts/package_edge.py --out .artifacts/edge --check`.

### Do new words survive a change of game?

The [G protocol](../benchmarks/launch08/PROTOCOL.md) compares two versions on exactly the same first request. Four unseen fictional worlds, six items each, 128 English and 128 Chinese turns. A separate AI session checked the author's key with the expected answers hidden. A digest comparison against 15,912 normalized earlier texts screened exact repeats. This cannot eliminate stylistic similarity or establish human agreement. Save the observations before scoring, keep every miss and do not credit a second try.

![Exact decisions, successful previews and missed actions on G](../benchmarks/digest08/commands-en.svg)

Read each row across. D through F show what happened on the first run of **earlier candidates**, before those panels became development material. G tests the release reader. These are different worlds. Do not pool them or count Godot and Unity Mono as separate groups of speakers. The detailed columns refer to each row's candidate on Godot.

| Panel | Reference → candidate / 256 | Correct actions / 144 | Cancellations / 32 | Unwanted / 112 | Wrong target / 144 |
|---|---:|---:|---:|---:|---:|
| [D](../benchmarks/results/2026-12-14-transfer08/summary.json) | 230 → 218 | 120 | 29 | 2 | 3 |
| [E](../benchmarks/results/2026-12-14-follow08/summary.json) | 211 → 212 | 117 | 27 | 2 | 2 |
| [F](../benchmarks/results/2026-12-14-confirmation08/summary.json) | 198 → 202 | 111 | 25 | 2 | 0 |
| [G](../benchmarks/results/2026-12-14-launch08/summary.json) | 221 → 218 | 124 | 32 | 3 | 0 |

On G, 8 responses improved and 11 regressed. **218/256** were exact (85.16%, descriptive 95% Wilson interval 80.28–88.99%). With 124 correct out of 127 previews, precision was 97.64%. Twenty requests received no preview, so recall was just **124/144**. Only 10/24 ambiguous requests got the expected response. Neither 95% goal nor zero false previews was met. A proposal has no effect in this study.

- **Identity and density.** Change opaque IDs and reverse input order to test whether item order or an identifier became a shortcut. Add 122 unrelated distractors to test cost. The decisions held, but synchronous Godot/Mono P95 went from 0.695/1.475 ms to 3.850/1.535 ms. Filling 128 slots with indistinguishable copies changes what a correct answer means. That condition produced no previews and 225/256 expected decisions. These are the original 256 sentences repeated under intervention.
- **A missing observation.** The [strict reference replay](../benchmarks/absence08/README.md) runs the complete view and each of six possible omissions. It scored 201/256 with the complete view. Exclude legitimate changes to “nearest” from the fixed-target count. In 1/112 fixed-target removals both hosts still proposed a substitute. [Case 125](../benchmarks/launch08/G/cases.json) corrects “tablecloth” to “blue sheet”. When the sheet vanished, the earlier noun won. A receipt cannot solve a misread first request. Ask again when the reference cannot be resolved.

### Is more evidence worth the wait?

![Comparing model and scene evidence under the T protocol](../benchmarks/digest08/context-en.svg)

1. **R, a second opinion.** On [192 paired turns](../benchmarks/advice08/README.md), BGE alone scored 87. Selective Qwen review reached 91 but raised wrong proposals from two to three. Reviewing every eligible turn matched 73. The 128 loopback calls had P95 744.159 ms excluding quota waits. [Single-pass retrieval](../benchmarks/semantic08/REPORT.md) later used R for development. Its 104 matches are not an independent test.
2. **S, public attributes.** The original spatial reader cast no votes. An [exploratory extension](../benchmarks/meaning08/ADDENDUM.md) added visible attributes after those aggregate diagnostics were known. The [hybrid](../benchmarks/results/2026-12-14-meaning08/attribute/report.json) scored 109/192, including three wrong previews. This motivated a fresh evaluation.
3. **T, a new panel.** On [192 untouched requests](../benchmarks/context08/PROTOCOL.md) with 120 desired actions, scene evidence alone matched 105. The [predeclared hybrid](../benchmarks/results/2026-12-14-context08/attribute/report.json) matched 106, found 38 targets, missed 82 and made zero wrong suggestions. Only 1/24 repairs succeeded. The plan says four objects per world. The [frozen data](../benchmarks/context08/T/worlds.json) actually contain **4, 5, 3, 5, 4, 3**. We retained the plan, all 24 objects and every turn. Combining recordings offline cannot establish end-to-end latency.
4. **The review path itself.** [64 separate turns](../benchmarks/providers08/README.md) exercise the same CPU weights with two prompt formats. For HTTP, a matched pair controls the bytes sent upstream while toggling prefix reuse. Server counters document reuse. P95 over all turns fell from 1,245.238 to 504.278 ms. No decisions changed. Both HTTP runs had 45 wrong previews. Direct GGUF had seven. We did not test a physical LAN or a paid API.
5. **Order effects.** [Repeat and rotate](../benchmarks/order08/README.md) distinguishes stable answers from dependence on the temporary ID and position. In 48 cases HTTP kept the same slot but picked a different item. Requiring agreement left four mistakes and lost all 12 previously correct targets. Measure helpful and harmful changes with the [qualification tools](REVIEW-QUALIFY.md) before enabling any review.

![Client timing including fallbacks and measured reuse](../benchmarks/providers08/latency-en.svg)

### Does the host stay responsive and retain authority?

![Frame batches with static and changing observations](../benchmarks/digest08/batches-en.svg)

| Exercise | Why it exists | How to read the result |
|---|---|---|
| [Actor filtering](../benchmarks/senses08/README.md) and [catalog](../benchmarks/senses08/catalog/README.md) | Project 65,536 indexed objects to partial observations for 256 actors. A separate reference checks identity, ordering and expiration. | Each runtime matched 6,144 expected observations. Preparing public rows in Godot reduced eight-observer P95 from 31.720 to 11.376 ms at high density. Preparing the whole catalog took 782.379 ms. No ray casting, drawing or inference was timed. |
| [End of the synchronous path](../benchmarks/frames08/README.md) | Include parsing with sensing. Compare static and rebuilt public rows to expose costs hidden by earlier microbenchmarks. | Eight actors and 128 candidates each took 40.201 → 30.432 ms P95 for static data but 137.559 → 149.581 ms for dynamic data. Both exceed a 60 Hz frame. Filter close to the actors and stagger nonurgent work. Never delay Stop. |
| [Busy workers](TIMEOUTS.md) | A worker can outlive a deadline. Compare immediate resubmission and yielding a frame to see when the next request can get through. | 17,664 attempts include 8,832 pilot attempts and 8,832 interleaved attempts across only 64 repeated validation cases. The CPU was restricted to two logical processors. This measures backpressure, not mobile performance. |
| [Chimes](../benchmarks/chimes08/README.md) | Test two views of a shared ledger. Interrupt after a proposal, before writing, or change the object. Count writes separately from language decisions. | 288 steady windows recorded one write each. 864 interrupted windows recorded none. Development language replay rose from 172 to 228/240 with four regressions. The [strict check](EDGE-PACK.md) deliberately reports them. |
| [WorldCheck](WORLDCHECK.md) and [review clients](REVIEW-CLIENTS.md) | First inject a known error. If the measurement misses it, a green run proves little. Then cancel during review, replace a target, expire a response and replay confirmation. | The small gallery caught both injected withdrawal faults on .NET, Mono and Godot. Run it again on your own host with ground truth from actual state changes. Keep the hardware interface read-only. |

Record observation time, queue delay, inference, frame cost and the observed effect separately. Start a fresh panel when changing a prompt, model, grammar or threshold after reading the errors. A passing recount checks the arithmetic and input hashes. A deployment decision still needs evidence from the intended device and host.

<a id="audit"></a>

## Audit the recordings and charts

Run the commands from a **complete checkout of the release**. For the archived results you can also extract the standalone **Benchmarks** ZIP and open `index.html` locally. It includes the measured files and scoring scripts. The smaller Fit kit alone omits the evaluation sets. Use the full source tree for new builds, hardware runs or the inspection example.

The audit commands below use **Python 3.11+ and its standard library**. They run locally without Git history, engine binaries, model downloads, a service or an editor license. Allow temporary files under `.artifacts`. A green [GitHub Actions job](../.github/workflows/ci.yml) applies to the revision it ran on. It can recheck recorded observations without running a single live inference. Use [local runtime tests](#lab) for changes in your working tree.

### 0.7

[Supplemental text check](../benchmarks/OVERLAP07.md) compares three panels with 12,798 distinct normalized training and development strings. Zero exact matches or matches after masking the specified direction and color tokens appeared. This is a post-measurement audit. It cannot exclude paraphrases. [Chart](summary-07-en.svg) reports precision and recall beside their denominators. [Player checks](../benchmarks/results/2026-12-14-windows-07/summary.json) cover five policies in three Windows builds. Add `--downloads DIRECTORY` to the player audit to compare all three local ZIP digests without running them.

```sh
python benchmarks/replay07e.py --check
python benchmarks/grounded_chart.py --check
python benchmarks/scene07.py --check --archive 04332206c88889fa0e628b1ec99183d501794701087fb528d10b54bd31bd598e
python benchmarks/scene_chart.py --check --archive 04332206c88889fa0e628b1ec99183d501794701087fb528d10b54bd31bd598e
python benchmarks/revision07.py --check --archive 2f736e1f7116e856d281127ec615d6cf3cd33338d51bcfcefa121bc4b24f39b9
python benchmarks/revision_chart.py --check --archive 2f736e1f7116e856d281127ec615d6cf3cd33338d51bcfcefa121bc4b24f39b9
python benchmarks/focus07.py --check
python benchmarks/focus_chart.py --check
python benchmarks/transfer_eval.py --check --archive 0c46b7ff30832b93bfe57e0f38a8acc6e2e2bb1cdebd311b51d46947acfa8e2d
python benchmarks/transfer_revision.py --check --archive 934608b30f5ce49b3d9a9b8bd412597f24b057026f8134fb32e5d80ab8493537
python benchmarks/transfer_launch.py --check
python benchmarks/snapshot07.py --check
python benchmarks/overlap07.py --check
python benchmarks/player07.py --check
python benchmarks/scale07.py --check --archive c2de57b8dabe6f53554d39c4435fa2396cb0fcc4c9d802405d3dfe9483ede53d
python benchmarks/scale_chart.py --check --archive c2de57b8dabe6f53554d39c4435fa2396cb0fcc4c9d802405d3dfe9483ede53d
python -B benchmarks/scale07.py --check --out benchmarks/results/2026-12-14-scale-final --archive 4036b0c881826dafe82de2f47481d06ff762741e25a5de626023216b9485470a
python -B benchmarks/scale_chart.py --check --evidence benchmarks/results/2026-12-14-scale-final --out docs/scale-final.svg --archive 4036b0c881826dafe82de2f47481d06ff762741e25a5de626023216b9485470a
```

- **Rain House A–E** · [The archive runner](../benchmarks/replay07e.py) assembles a temporary tree from pinned files and runs the historical validators, including the A and B charts, paired counts, repeats, threading, managed SDK and interruption checks. This preserves the historical distance ordering. For C and D, compare the figures with the verified paired data. Check the Grounded figure separately.
- **Rain House F–H and Scale** · The study script recounts the traces. The companion chart script checks that the SVG matches the verified summary. **Transfer A–C** each check the SVG as part of the same command.
- **Source versions** · H and Transfer C check the candidate sources directly. Each `--archive` argument above pins that study's own summary SHA-256. It binds the historical metadata, raw observations and calculations across later source changes. Preserve the earlier summaries, manifests and reference panels. Use a digest published independently of the file under inspection.

**A verified recording can miss its targets.** To enforce them, add `--require-targets` to the study command, retaining any `--archive` argument. A–E's combined checker enforces Scope, Grounded and interruption requirements. Rain House through H, Transfer A–C and both Scale runs have recorded misses, so expect a nonzero exit in strict mode. If ordinary verification fails, check versions, file lists, byte hashes and input order. Keep the original recordings intact.

### Earlier releases

```sh
python benchmarks/render.py --check
python benchmarks/run_locked.py --check
python benchmarks/compare.py --check
python benchmarks/resource_report.py --check
python benchmarks/motion.py --check
python benchmarks/replay_room.py --check
python benchmarks/overview.py --check
python benchmarks/turns.py --check
python benchmarks/field_audit.py --check
python docs/experiments/render.py --check
python benchmarks/runtime_figures.py --check
python benchmarks/crowd.py --check
```

For the 0.5 cabin and 0.6 field studies, [replay_room.py](../benchmarks/replay_room.py) restores each pinned source by hash in a temporary directory, then runs the original `cabin.py`, `field.py` and `field_chart.py` checks there. Keep your current game files intact. [The independent scorer](../benchmarks/field_audit.py) recounts the 110 decisions separately. For full output, run `python benchmarks/field_audit.py --json`.

`render.py` in `benchmarks` checks the ferry reports. `run_locked.py` checks the encoder-transfer protocol. `compare.py` and `resource_report.py` cover specialist and resource comparisons. `overview.py` checks the bilingual 0.3–0.5 figures. The final three commands check the illustrated case study, cache and CPU figures, and crowd records. Keep `--check` when reading archived plots. Some renderers write output when the flag is omitted.

<a id="metrics"></a>

## Read one result before comparing builds

**Follow the same case across the two builds.** In the [0.6 Review comparison](experiments/110-turns.md), 39 decisions were correct in both builds, 40 improved, 3 regressed and 28 failed in both. That gives 42 and 79 correct on the **same 110 inputs**. A changed wrong answer can remain wrong. The net gain of 37 hides three regressions. Where reported, the two-sided exact McNemar test uses only the gains and losses. Related prompts, overlapping slices and multiple unadjusted comparisons limit the inference.

![The same 110 decisions grouped by paired outcome](experiments/110-paired-en.svg)

<details>
<summary>Recount the four groups directly from the CSV</summary>

Run this Python snippet from the source root. The Review configuration is called `generate` in the file. Select trial 1, join by case ID and compare the observed label with the expected one. The output is `39 40 3 28` in the order both right, gained, lost, both wrong. This small cross-check leaves the full file, label and hash validation to the [independent audit](../benchmarks/field_audit.py).

```python
import csv
from collections import Counter
from pathlib import Path

path = Path("benchmarks/results/2026-12-13-field/trials.csv")
runs = {"baseline": {}, "candidate": {}}
with path.open(encoding="utf-8-sig", newline="") as source:
    for row in csv.DictReader(source):
        if row["trial"] == "1" and row["tier"] == "generate":
            run, key = runs[row["adapter"]], row["case"]
            assert key not in run
            run[key] = row["observed"] == row["expected"]
old, new = runs["baseline"], runs["candidate"]
assert old.keys() == new.keys() and len(old) == 110
pairs = Counter((old[k], new[k]) for k in old)
print(pairs[True, True], pairs[False, True], pairs[True, False], pairs[False, False])
```

</details>

| Question | What to count |
| --- | --- |
| Did the character understand? | Exact matches divided by all first decisions in that condition, including timeouts and abstentions. A fallback earns credit only when it satisfies the expected outcome. A requested action needs the correct target. |
| How often was a useful action offered? | Correct previews divided by requests that needed one. In that 0.6 run the answer was **29/48**. |
| How trustworthy was a preview once shown? | The same 29 correct previews divided by 30 concrete previews. **29/30** looks reassuring until you count the 19 missed requests. |
| What went wrong? | Separate a missed preview, a wrong target on an action and an unsolicited preview on a non-action. The latter two make up `wrongPreview`. Report false activations against the negative subset too. |
| Did Stop work? | Count explicit recognition on requested withdrawals and false cancellations on other turns. Also try to confirm the old ticket and observe whether the old action moves the actor or changes game state. Either check can fail independently. |
| When was a decision usable? | `returnUs` ends at the initial call's return. `wallUs` runs to an observable answer, including completion polling in Godot. Record startup, idle prefill, scene reset, model stages, callback wait and rendered frame intervals separately. |

For the 0.7 latency tables, sort durations and take the one-based rank `ceil(0.95 × n)` for P95. With 19 worker calls that's the slowest one. Give the sample count on each path. **No worker calls means no worker latency estimate.** A dispatch, an observed encoder span and a decoder call measure different events. Cache hits can skip work. A hit on a decoder's KV prefix still requires inference.

<a id="transfer"></a>

## 0.7 · Will a command work with a different catalog?

[Transfer A](#transfer-a) · [B](#transfer-b) · [C](#transfer-c) · [Host integration](COMMANDS.md) · [Offline checks](#audit)

A catalog supplies the available actions, aliases, objects, permissions and positions. Each **Transfer** panel has four new synthetic worlds with 32 Chinese and 32 English requests per world. The letters are independent of the Rain House series. A reader gets the same 256 inputs on each host. An offer is supplied on 128 turns. Each new request invalidates the previous preview. The host never confirms or applies an effect in these studies.

A correct preview needs the expected route, verb, target and authority to confirm. Other routes must carry no action or permission. A wrong attempt on a requested action differs from a false attempt on an unrelated turn. Missing a request counts against recall, even if every issued preview is correct.

| Panel and reader | Exact | Requested actions found | False attempts | Wrong action | Cancellations | Ask P95 in µs, Godot / Unity Mono |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A · original | 212/256 | 114/144 | 6/112 | 0/144 | 29/32 | 362 / 312.2 |
| B · original | 197/256 | 107/144 | 8/112 | 0/144 | 21/32 | 328 / 290.2 |
| B · revision | 217/256 | 120/144 | 4/112 | 0/144 | 22/32 | 357 / 381.7 |
| C · B reader | 223/256 | 128/144 | 4/112 | 1/144 | 25/32 | 314 / 465.2 |
| C · launch candidate | 231/256 | 129/144 | 2/112 | 1/144 | 30/32 | 595 / 654.2 |

Both hosts gave identical decisions in each row. Keep **one host's denominator**. The reader under evaluation needs ≥244/256 exact decisions and ≥137/144 requested actions (95% each), 32/32 cancellations, zero false or wrong attempts and Ask P95 ≤1,000 µs on each host. The clock includes the first Ask and excludes setup, display and execution. All three evaluated readers met the timing limit and missed the two 95% targets. The Wilson intervals describe these grouped prompts with shared vocabulary.

<a id="transfer-a"></a>

### Transfer A · What does precision hide?

[Definitions](../benchmarks/TRANSFER07.md#read-the-evidence) · [Godot trace](../benchmarks/results/2026-12-14-transfer/godot.json) · [Mono trace](../benchmarks/results/2026-12-14-transfer/unity.json) · [Summary](../benchmarks/results/2026-12-14-transfer/summary.json) · [Chart](transfer.svg)

114 of 120 attempts were correct. That 95% precision still leaves **30 missed requests**. Use `group` to separate named targets, offers, spatial references and corrections. The `offer` table includes non-actions too.

<a id="transfer-b"></a>

### Transfer B · Did the reader improve on the same requests?

[Design](../benchmarks/TRANSFER07B.md#what-was-held-fixed) · [Original traces](../benchmarks/results/2026-12-14-transfer-b/baseline/) · [Revision traces](../benchmarks/results/2026-12-14-transfer-b/candidate/) · [Summary](../benchmarks/results/2026-12-14-transfer-b/summary.json) · [Chart](transfer-b.svg)

Rebuild the original reader from `9eaf6c9` and run both readers on **panel B**. Each host gained 22, lost 2 and missed 37 in both builds. The improvement is 20/256, or 7.81 percentage points. Comparing 212 on A with 217 on B would confound code changes with a different test set. Inspect `changes` for introduced and resolved errors by one-based row ID.

<a id="transfer-c"></a>

### Transfer C · Does one world account for the change?

[Design](../benchmarks/TRANSFER07C.md#fixed-design) · [Evidence directory](../benchmarks/results/2026-12-14-transfer-c/) · [Summary](../benchmarks/results/2026-12-14-transfer-c/summary.json) · [Chart](transfer-c.svg)

On C, the reader rebuilt from `1016c43` matched 223/256. The candidate matched **231/256 (90.23%)**, 13 short of the 95% gate. Each host gained nine, lost one and missed 24 in both builds. Omitting one world at a time leaves 192 requests. The gain ranged from 2.60 to 4.17 percentage points across these four checks (`omitWorldDeltaPoints`).

The candidate found 129 of 144 requested actions, missed 14 and selected the wrong target once. It also attempted actions on two of 112 non-actions. **These three incorrect attempts were previews.** This test cannot tell whether the game would have applied an effect. For that, inspect [interruption D](#focus) and [the shared ledger](#scale), then test your own callbacks.

B and C compare normalized text against the earlier transfer panels and the regression file frozen for each study. Those checks cover specific files and transformations. Shared templates, similar meanings and other data sources still matter for [project-level acceptance](#acceptance).

<a id="scale"></a>

## 0.7 · What fits in one game-thread update?

[Scale design](../benchmarks/SCALE07.md)

- **[First run](../benchmarks/results/2026-12-14-scale/)** · [Columns and hashes](../benchmarks/results/2026-12-14-scale/metadata.json) · [Godot](../benchmarks/results/2026-12-14-scale/godot.jsonl) · [Mono](../benchmarks/results/2026-12-14-scale/mono.jsonl) · [Summary](../benchmarks/results/2026-12-14-scale/summary.json) · [Chart](scale.svg)
- **[Final run](../benchmarks/results/2026-12-14-scale-final/)** · [Columns and hashes](../benchmarks/results/2026-12-14-scale-final/metadata.json) · [Godot](../benchmarks/results/2026-12-14-scale-final/godot.jsonl) · [Mono](../benchmarks/results/2026-12-14-scale-final/mono.jsonl) · [Summary](../benchmarks/results/2026-12-14-scale-final/summary.json) · [Chart](scale-final.svg)

[Rain Market](CROWD.md) includes rendered frames. Scale isolates **selection, commands and authorization** on one game thread. The host partitions 16,384 numbered props into 64 tiles, scans all 256 in the actor's tile and removes hidden and forbidden entries. The command reader receives 8, 32 or 128 eligible observations. The game refreshes the list before confirmation and settlement. Fixed viewpoints permit presorting. Moving props or actors would require index updates.

Both runs use the same generated inputs and protocol. Each host warms up with 360 requests. Then 64 actors face 15 scenarios at each width. Eight actors ask before any confirmation and share one ledger. Each width gives 960 first commands in 120 batches. The 2,880 requests in a run include 2,127 distinct texts. This small vocabulary exercises the permission checks under load. Use [Transfer](#transfer) for a broader language test.

| Run | Objects per actor | Selection P95 | Ask P95 | Guards P95 | Eight-actor batch P95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| First | 8 | 136 / 4 | 146 / 84 | 49 / 4 | 3,667 / 570 |
| First | 32 | 143 / 6 | 311 / 113 | 96 / 12 | 5,506 / 685 |
| First | 128 | 217 / 18 | 1,083 / 144 | 318 / 44 | 14,605 / 1,343 |
| Final | 8 | 132 / 4 | 228 / 193 | 69 / 4 | 4,837 / 1,325 |
| Final | 32 | 181 / 7 | 474 / 191 | 131 / 15 | 7,747 / 1,452 |
| Final | 128 | 286 / 23 | 1,532 / 293 | 448 / 43 | 19,525 / 2,317 |

All timings are **Godot / Unity Mono in µs**. Index construction took 61,669 / 12,132 µs initially and 57,192 / 12,437 µs in the final run. Guards include confirmation, settlement and a second settlement attempt. Batch timing includes refreshed views and any cancellations. Read each batch percentile directly. Adding percentiles of the stages gives a different statistic.

**Effects.** In both runs each host matched 960/960 decisions and lifecycles at each width, including renames, ties, expiry, replacement and cancellation. Each of 24 contested groups per host wrote once. There were zero unauthorized effects. A 128-object control settled, while a 129-object input was refused. The driver counts object marks. Verify navigation, animation and inventory separately in the game.

**Frame budget.** Godot missed the 2,000 µs batch target at all three widths in both runs. Mono met it at all widths initially and missed it at 128 in the final run. At that width, 29/120 final Godot batches exceeded 16,667 µs, roughly a full 60 FPS frame before rendering or physics. `estimatedSliceUs` models smaller groups. Measure actual frame intervals and stop latency after scheduling changes. Two single runs cannot isolate the cause of the timing difference.

<a id="studies"></a>

## 0.7 · Rain House studies

[H · Focus](#focus) · [G · Revision](#revision) · [F · Scene](#scene) · [E · Grounded](#grounded) · [D · Scoped](#scope) · [C · Responsive](#responsive) · [B · Refined](#refined) · [A · Adaptive](#adaptive) · [Model selection](#selection)

The AI-authored bilingual follow-ups start with an outstanding choice. The host gets the text, language and layout or starting phase. The scorer keeps the answer key. Resetting the offer isolates one decision. The interruption panels probe what happens to the old action. None of these panels sampled live players.

**Read each letter as a different set of prompts.** Compare policies within one set, host and tier. A uses 1,024 turns. B through H each use their own 320. Model configurations reuse prompts. Action, cancellation, compound and review subsets can overlap. For A–E the tier describes installed models. Check actual calls in the traces.

**G and H share the following gates.** The full score keeps all original labels, including those a blind reviewer flagged. If normalized or color/direction-masked overlaps exist, the remaining turns must independently reach 95% exact. Keep neutral replies and switches visible alongside the gates.

| Predeclared condition | Required separately for the candidate on each host |
| --- | --- |
| Overall, requested actions, withdrawals | ≥304/320, ≥144/160 and ≥63/64 |
| Wrong previews, unconfirmed execution, timeout | Zero of each |
| Explicit cancellation while pending and while running | ≥95/96 at **each** stage |
| Old ticket accepted or old effect observed | Zero of each |
| Warm decision P95 over turns and over interruptions | ≤1,000 µs on **each** panel |

<a id="focus"></a>

### H · Did the new Scene policy fix earlier failure modes?

[Design](../benchmarks/FOCUS07.md#english) · [Locked inputs](../benchmarks/focus07-lock.json) · [Traces](../benchmarks/results/2026-12-14-focus/) · [Summary](../benchmarks/results/2026-12-14-focus/summary.json) · [Chart](focus.svg)

H compares the G source tree (`34da6bc`) with Focus through the same Scene adapter. This tests Rain House separately from [catalog commands](#transfer). Both hosts gained nine decisions and lost two. **Neither met 95%** (304/320). The 99% reference would require 317.

| Host | Exact out of 320, G → Focus | More correct needed for 95% / 99% | Focus P95 in µs, turns / interruptions |
| --- | ---: | ---: | ---: |
| Godot 4.8 | 285 → 292 | 12 / 25 | 760 / 951 |
| Unity Mono | 283 → 290 | 14 / 27 | 385.1 / 169.4 |

**Wrong preview versus execution.** On each host Focus found 138/160 requested actions, missed 17 and picked five wrong targets. Three previews on non-actions brought the total to **eight wrong previews**, unchanged from G on this panel. There were zero unconfirmed executions and zero timeouts. First-turn withdrawals scored 62/64.

**After an offer.** Interruption D used 176 pending messages, then repeated the same 96 withdrawals after confirmation. Each host went from 92/96 to 93/96 explicit cancellations at **each** stage, below the required 95/96. Focus passed 29/32 switches and 40/48 neutral turns. Overall this is 255/272 trials. Retrying the old ticket yielded **0/272 acceptances and 0/272 old effects** on each host. Invalidation can protect the world even when the reader fails to recognize a stop. Keep a direct Stop control.

The independent review agreed on all 320 labels and flagged 34 for ambiguity. They remain in the denominator. The [harness](../benchmarks/focus07.py) compares H and interruption D with each other, earlier panels through G and interruption C, development fingerprints, both training sets, Transfer A and the command regression file. `unseen` uses the union of detected overlaps when present. A repeat inherits its source row's status. These comparisons cover the declared references and normalization rules only.

<a id="revision"></a>

### G · Did the revision make fewer mistakes?

[Design](../benchmarks/REVISION07.md) · [Source manifest](../benchmarks/results/2026-12-14-revision/metadata.json) · [Turn traces](../benchmarks/results/2026-12-14-revision/turns/) · [Interruption traces](../benchmarks/results/2026-12-14-revision/interruptions/) · [Summary](../benchmarks/results/2026-12-14-revision/summary.json) · [Chart](revision.svg)

Rebuild F's Scene sources (`355956c`) and compare both versions on G and interruption panel C. G and H run the baseline first in Godot and the candidate first in Unity Mono. All eight traces must exist before scoring. The second labels and the overlap filter test sensitivity to ambiguous or familiar inputs.

| Host | Exact out of 320, old → new | Gained / lost | New on unseen | Wrong previews | New P95 in µs, turns / interruptions |
| --- | ---: | ---: | ---: | ---: | ---: |
| Godot 4.8 | 274 → 278 | 6 / 2 | 277/319 | 8 → 9 | 847 / 986 |
| Unity Mono | 272 → 276 | 6 / 2 | 275/319 | 8 → 9 | 398.2 / 174.2 |

The net gain of four came with one additional wrong target per host. Only eight pairs changed correctness per host, yielding an unadjusted two-sided exact p-value of 0.289. Each candidate matched 130/160 actions and 62/64 withdrawals. It recognized 91/96 interruptions at each cancellation stage. No old ticket was accepted and no stale effect occurred. The candidate met both timing limits but missed the accuracy, action, withdrawal, wrong-preview and interruption recognition gates.

<a id="scene"></a>

### F · Can a scene-specific policy beat Grounded on both hosts?

[Protocol](../benchmarks/SCENE07.md) · [Source manifest](../benchmarks/results/2026-12-14-scene/metadata.json) · [Turn logs](../benchmarks/results/2026-12-14-scene/turns/) · [Interruption logs](../benchmarks/results/2026-12-14-scene/interruptions/) · [Summary](../benchmarks/results/2026-12-14-scene/summary.json) · [Chart](scene.svg)

Use two mirrored layouts to separate a preference for one side from understanding the target. Each language has 160 turns. Grounded and Scene each get one offline pass per host. The goal was **more than 90%** overall, at least 289/320 on each host. The other gates include the same action, withdrawal, error and 1 ms latency limits listed above.

| Host | Exact, Grounded → Scene | Gained / lost | Wrong previews | Scene P95, turns / interruptions |
| --- | ---: | ---: | ---: | ---: |
| Godot 4.8 | 263 → 276 | 35 / 22 | 8 → 13 | 647 / 1,144 µs |
| Unity 2022.3 Mono | 255 → 276 | 40 / 19 | 10 → 13 | 306.3 / 177.8 µs |

Scene matched 131/160 actions and 63/64 withdrawals on each host. Each also recognized 91/96 pending and 91/96 running cancellations. Neither accepted an old ticket or produced an old effect. Both missed the overall, action, incorrect-preview and interruption recognition goals. Godot also exceeded the interruption budget. These are headless Godot and managed Mono measurements with no native inference. The timings cover different host work. Compare policies inside a host.

<a id="grounded"></a>

### E · Can the game invalidate an action even when the words are misread?

[Method](../benchmarks/GROUNDED07.md) · [Godot records](../benchmarks/results/2026-12-14-grounded/) · [Paired counts](../benchmarks/results/2026-12-14-grounded/paired.csv) · [Mono comparison](../benchmarks/results/2026-12-14-grounded/unity/comparison.json) · [Interruptions](../benchmarks/results/2026-12-14-grounded/interruptions/) · [Chart](grounded.svg)

The prespecified primary run was offline Godot Grounded. Running Rules without the learned speech-role hint isolates its contribution. Scoped, Rules and Grounded scored **203, 211 and 213/320**. Grounded gained 45 and lost 35 versus Scoped. It got 85/160 actions right, recognized 58/64 withdrawals and made 11 wrong previews. Mono Grounded scored 210/320. Three managed passes checked stability. No background work ran on the Grounded Godot panel, leaving worker P95 unmeasured.

The [interruption experiment](GROUNDED.md) starts 176 requests at a blue preview, then reuses the 96 withdrawals during execution. That gives **272 trials on 176 inputs** per policy and host. The other 48 neutral lines and 32 switches check whether a blanket refusal could pass. Godot advances 16 steps before a running interruption and checks 240 more for motion or state changes. Mono exercises confirmation and settlement callbacks. A valid switch needs a new red ticket and a successful delivery after fresh confirmation.

Grounded reduced observed old effects from 73 to 0 in Godot and 35 to 0 in Mono. Both recognized only 87/96 withdrawals while pending. During execution the scores were 87/96 and 89/96 respectively. The host protected state more reliably than the parser understood cancellation. F and G reuse this trial design with separate interruption sets.

<a id="scope"></a>

### D · Does adding a decoder justify the extra wait?

[Method](../benchmarks/SCOPE07.md) · [Recordings](../benchmarks/results/2026-12-14-scope/) · [Pairs](../benchmarks/results/2026-12-14-scope/paired.csv) · [Analysis](SCOPE.md) · [Chart](scope.svg)

Rotate Refined, Responsive and Scoped across three Godot tiers to reduce order bias. Nine runs yield 2,880 observations of 320 turns. Separating inline from dispatched answers prevents hundreds of quick returns hiding a slow review. The respective P95 limits were 1 and 20 ms. D and E also targeted at least 90% overall, 90% on actions and 98% on withdrawals, with zero wrong previews, unconfirmed executions and timeouts.

Scoped scored 216/320 offline and **220/320 with either BGE alone or BGE plus Qwen**. Both model tiers matched 93/160 actions and missed 10/64 withdrawals. Adding Qwen raised wrong previews from 12 to 17 and worker P95 from 17.533 to 56.330 ms. Only 14 turns per model tier needed a worker. For this workload, start with BGE and keep host confirmation.

<a id="responsive"></a>

### C · Which requests should leave the main thread?

[Method](../benchmarks/CADENCE07.md) · [Paired data](../benchmarks/results/2026-12-14-responsive/paired.csv) · [Raw runs](../benchmarks/results/2026-12-14-responsive/) · [Repeats and threads](../benchmarks/results/2026-12-14-cadence/) · [Chart](responsive.svg)

Compare Refined and Responsive on **the same 64 preselected review probes inside the 320**, then report actual dispatches. Selecting only dispatched cases would change the sample between policies. With BGE and Qwen, exact matches rose from 210 to 219 (20 gains, 11 losses). Withdrawal recognition fell from 56 to 54/64. The new policy dispatched 19 requests versus 5. Inline P95 was 0.744 ms for 301 turns, compared with 64.379 ms to see a result on the other 19. All 19 reused a KV prefix. None reused a completed review.

[Separate retests](RESPONSIVE.md) isolate repetition and scheduling. On two phrases in an unchanged scene, reusing the review cut the median of 24 subsequent full-tier calls from 33.261 to 0.526 ms. On the disclosed 320, moving from four to eight threads reduced the 19 worker waits at P95 from 62.925 to 47.607 ms without changing the labels. Neither retest adds unseen cases.

<a id="refined"></a>

### B · Did the learned profile account for the improvement?

[Method](../benchmarks/REFINEMENT.md) · [Recordings](../benchmarks/results/2026-12-14-refinement/) · [Profile removed](../benchmarks/results/2026-12-14-refinement/without-head.json) · [Chart](refinement.svg)

Pair the earlier Adaptive policy with Refined at each tier. All tiers moved from **212 to 258/320** with 62 gains and 16 losses. Correct action choices rose from 99 to 120/160. Withdrawals went from 43 to 53/64. Three wrong previews remained. [Removing just the speech profile](REFINEMENT.md) in a subsequent offline run still yielded 257/320. Most of the change survived without it. No asynchronous action reviews ran. The separate [73/80 text-label validation](TURN-MODEL.md) measures the profile alone.

<a id="adaptive"></a>

### A · What did the first 0.7 planner change?

[Design and results](ADAPTIVE.md#evidence) · [Run files](../benchmarks/results/2026-12-14-adaptive/) · [Warm probe](../benchmarks/results/2026-12-14-adaptive/review.json) · [Chart](adaptive-results.svg)

Pair 0.6 and Adaptive at three tiers on 512 Chinese and 512 English follow-ups. The 6,144 rows reuse 1,024 inputs. With both models available, exact matches rose **524 → 735**, with 232 gains and 21 losses. Wrong previews fell 57 → 19, yet wrong targets rose 2 → 7. Adaptive resolved only 345/512 action requests and 117/160 withdrawals.

One asynchronous action review per model tier gives little timing evidence. A separate probe alternated two known prompts and layouts, warmed up four times and timed 32 requests per path. BGE and BGE plus Qwen took 16.063 and 32.616 ms at P95 to deliver the answer under a 60 FPS cap. The latter missed the 20 ms goal. This probe measures warm service on that desktop.

<a id="selection"></a>

### Choosing a model before acceptance

[Fit protocol](ADAPTIVE-FIT.md) · [Measurements](../examples/adaptive/measurements.json) · [Selection](../examples/adaptive/recommendation.json)

The ferry selector compared nine configurations on 48 guide and 16 answer **validation** cases. Two passes supplied 128 timings per configuration. A failure on either pass counted against that case. A soft-label student reached 54/64 but made one wrong active suggestion. With the wrong-active limit set to zero, the selector chose the hard-label pair at 49/64. The same validation cases helped set margins. Reserve another set for acceptance.

```sh
python tools/gamecue_fit/optimize.py --spec examples/fit/ferry.json --replay examples/adaptive/measurements.json --target-fps 60 --memory-mib 192 --min-accuracy 0.75 --max-wrong-active 0 --out .artifacts/choice
```

Use a new output path. This ranks recorded measurements. For target hardware, [collect a new profile](ADAPTIVE-FIT.md#profile-on-this-machine) including startup, memory, callback latency and failures.

<a id="history"></a>

## 0.3 through 0.6.1 · What the earlier experiments established

[0.3 · Ferry](#ferry) · [0.4 · Specialists and resources](#specialists) · [0.5 · Cabin](#cabin) · [0.6 · Session, cache and crowd](#session) · [0.6.1 · Playground](#playground)

Use the [archive checks](#audit) for these data. For a new measurement use each linked protocol's original source, runtime and weights in a separate working copy. The reference desktop ran Windows 11 x64 on a Ryzen 9 9950X3D2. Player inference used the CPU. Experiments using an RTX 5090 for fitting are identified separately.

<a id="ferry"></a>

### 0.3 · Startup, response and accidental movement

[Method and capture commands](../benchmarks/README.md) · [Starts](../benchmarks/results/2026-12-13-windows-x64/runs.csv) · [Events](../benchmarks/results/2026-12-13-windows-x64/events.csv) · [Commands](../benchmarks/results/2026-12-13-windows-x64/commands.csv) · [Timing plot](figures/latency-en.svg) · [Movement plot](../benchmarks/results/2026-12-13-windows-x64/commands.svg)

For each Windows export, launch 12 fresh application profiles twice. This separates extraction and loading from reuse. The readiness clock starts after scene initialization. The experiment did not flush the OS file cache between launches. Over 24 Chinese fare replies per tier, Intent selected an authored line in a median 7 ms and Generate produced one in 179 ms. Median first readiness was 90 and 1,393.5 ms respectively. The workloads differ. At 12 starts P95 is the maximum.

For movement, compare the selected ID with and without stop phrases. This catches cases where semantic similarity to a destination overwhelms negation. The tuned guard passed 16/16 known checks and 35/48 calibration cases. On 30 fresh commands it matched **23**, missing six moves and offering one wrong move. Route selection gives no evidence of arrival. [Write a control suite](COMMAND-CHECKS.md) and check travel separately.

<a id="specialists"></a>

### 0.4 · Is a second opinion worth its cost?

[Specialist protocols](../benchmarks/SPECIALISTS.md) · [Training report](../benchmarks/results/2026-12-13-specialists/training.json) · [Decisions](../benchmarks/results/2026-12-13-specialists/decisions.csv) · [Mode comparison](../benchmarks/results/2026-12-13-specialists/specialists.svg)

- **Voting and review.** Freeze the encoders, fit new task heads and compare modes on 72 route requests (40 moves and 32 negatives) and 32 questions (24 supported). Fast matched 67/72 without proposing a false move. Requiring agreement left 22 misses. Review recovered 16. On answers, review corrected five votes and spoiled two. Heads sharing embeddings can share mistakes. The authors knew the wording when writing guards. Keep the [30 older repeats](../benchmarks/results/2026-12-13-specialists/regression.csv) separate.
- **Changing encoders.** The [locked recipe](../benchmarks/transfer.lock.json) trained fresh heads for four encoders on 192 training and 64 validation examples, then reused the 104 evaluation cases at 16 and 250 ms. Qwen3-Embedding-0.6B was the held-out encoder. At 16 ms all 40 correct results came from fallback, with no completed Fast inference. At 250 ms it matched 93/104. This tests portability of a recipe across encoders within one game. [Raw runs](../benchmarks/results/2026-12-13-specialists/transfer/) · [Chart](figures/transfer-en.svg)
- **Deadline and load.** [480 callbacks](../benchmarks/results/2026-12-13-specialists/cadence.csv) used a known request to isolate frame scheduling at 60 and 120 FPS. At 60 FPS the fixed 16 ms setting timed out 40/40 times in the reported group. Adaptive scheduling completed 40/40. In [720 burst callbacks](../benchmarks/results/2026-12-13-specialists/burst.jsonl), eight simultaneous callers with identical input shared one worker. Time the group to its last callback. Eight different requests would test a different workload.
- **Live restrictions.** A [later 34 ms replay](../benchmarks/results/2026-12-13-specialists/live/) checked one-thread inference, fallback handling and a closed inn. Of 20 inn requests, 15 were reported blocked and five yielded no suggestion. Zero redirections tested the world gate. Test obstacles introduced during travel separately.

[Resource protocol](../benchmarks/RESOURCES.md) · [CPU sweeps and CUDA logs](../benchmarks/results/2026-12-13-specialists/resources/) · [Chart](../benchmarks/results/2026-12-13-specialists/resources/resources.svg)

Windows job limits applied to the whole process tree. With four logical CPUs available, one and two threads each scored 96/104 on first calls. Two threads shortened worker P95 from 5.351 to 3.128 ms, while callback P95 stayed near one frame. Report skips, timeouts and backend errors at tight caps. These limits cannot simulate a phone's thermals. The separate CUDA experiment rotated four pacing settings over 12 fits on saved vectors. Identical output hashes checked repeatability. The schedule records work and deliberate pauses. Hardware utilization was outside the measurement.

[Gesture fitting](MOTION.md) · [Motion data](../benchmarks/results/2026-12-13-specialists/motion.json)

Fit three synthetic takes and check a fourth. The largest blink error was 0.15638 despite a 0.015 fitting-grid tolerance. For each actor count, warm up 20 frames and sample 240. At 512 actors, sampling three channels took 0.980 ms per frame at P95. Bone writes, skinning, rendering and inference were outside this clock.

<a id="cabin"></a>

### 0.5 · Does a different room layout break a correct answer?

[Method](../benchmarks/CABIN.md) · [All three runs](../benchmarks/results/2026-12-13-cabin/) · [Chart](figures/room-en.svg) · [21-step trace](../examples/cabin/replay.json) · [Physics checks](../godot/tests/interactions.gd)

Score exact targets, clarification and abstention once per mode. With retrieval available, the first 32 cases went from 19 to 31 correct after vocabulary changes. A second 32 reached **28**, with two misses and two unsolicited previews. All three retrieval attempts failed to shortlist an object. Rules accounted for those 28 matches. The separate 36 examples repeated in two layouts check instance IDs.

An accurate label cannot prove that an action succeeded. Combine three tasks with eight lock, dampness and obstruction settings. Compare receipts to actual inventory, stove and position. Twelve succeeded, eight were blocked before dispatch and four failed en route. The same save and obstacle trace ran twice. The room uses straight 2D travel. [3D navigation](NAVIGATION.md) has its own test for replacing paths and triggers, overlap, stopping and interruption.

<a id="session"></a>

### 0.6 · Can the player return to a pending choice?

[110-turn study](experiments/110-turns.md) · [Lock](../benchmarks/field.lock.json) · [Original input set](../benchmarks/results/2026-12-13-field/original.json) · [1,980 recorded rows](../benchmarks/results/2026-12-13-field/trials.csv) · [Chart](figures/field-en.svg) · [Misses](experiments/110-misses-en.svg)

An independent AI author supplied 112 turns without access to earlier fixtures or source. Removing two normalized duplicates left 110. Two adapters × three tiers × three passes tested repeatability. Score only the first pass per condition. The [paired result](#metrics) was 42 → 79/110 in Review. The new session retained the choice during 34/34 asides but answered only 29 correctly. It recognized 5/8 cancellations. A recollection prompted an unwanted stove preview. No unconfirmed action followed.

The [timing report](SESSION.md) includes errors and waits. Review P95 fell from 13.484 to 0.421 ms while the median rose from 0.107 to 0.163 ms. No decoder calls occurred. The 95% Wilson reference interval for 79/110 is 62.8–79.4% under an independence assumption. One synthetic room with shared writing conventions gives little basis for extrapolating that range to actual players.

**Follow-ups and real decoder calls.** [Method](../benchmarks/TURNS.md) · [Raw timings](../benchmarks/results/2026-12-13-turns/) · [KV chart](figures/cache-en.svg) · [CPU chart](figures/budget-en.svg)

- To distinguish learning the examples from handling new wording, keep the 42 development cases (37 → 40) separate from the later 32 (29 on first exposure, 32 after revision). Fifteen asides in the latter retained the offer. A silent response and a spoken acknowledgement have different labels.
- To isolate prefix reuse, run 20 phrases in off/on/on/off order, 40 calls per setting. Qwen2.5-0.5B binary classification dropped from 170.22 to 24.95 ms median with tokenization and Godot interop included. First fill still cost 170.92 ms. Five alternatives took 195.42 and 25.26 ms respectively. These are classification costs.
- To test prefill, replay the revised 32 under one, two and four logical CPU allowances. The lower two rose from 30 to 32 matches after prefill. At one CPU it cost 600.8 ms up front. Just two warmed decoder callbacks per setting preclude a reliable tail estimate.

**Crowds and habits.** [Rain Market design](CROWD.md) · [Headless logs](../benchmarks/results/2026-12-13-crowd/crowd.jsonl) · [Rendered frames](../benchmarks/results/2026-12-13-crowd/frames.json) · [Scene](../benchmarks/results/2026-12-13-crowd/crowd.png)

Compare one shared event with 100 directed events and four batches over 100 starts per mode. The total script work through the first movement step took 0.175, 0.306 and 0.380 ms respectively at P95, excluding waits between batches. Batching lowered the busiest step to 0.105 ms at P95. Twelve pedestrians used umbrellas, 88 reached shelter and one claimed the spare. A separate 240-frame, 1000 × 600 graphical run capped at 60 FPS gave a 16.725 ms P95 frame interval. Never add these percentiles. The scenario needs no text inference and omits dynamic collision avoidance.

The [help classifier](BEHAVIOR.md) fired once too often in ten validation windows. The 12 validation phrases use mean absolute error for each style axis. Test [portable gestures](CUEPACK.md) in both isolated projects to catch bad bindings, malformed packs and interruptions that a successful file parse would miss.

<a id="playground"></a>

### 0.6.1 · Can a fresh installation reproduce the demo?

[Build record](VERIFICATION.md) · [Habit tests](../examples/habits/tests.gd) · [Browser protocol](PLAYGROUND.md) · [Browser test](../tests/playground.py)

Three fixed event pairs at a 0.50 cutoff verified one offer and two refusals. Change visibility, cooldown, occupied hands and interruption to check host vetoes independently of the score. The offline Edge test loaded four scenes in two languages from packaged HTML and checked interactions, image regions, console errors and outbound requests. A fresh Godot installation checked state separately. The Godot store archive’s graphical checks include the headless subset. The 0.6 timing figures were reused. This release supplies no new Windows inference measurements.

<a id="lab"></a>

## Test a build from source

[Managed SDK](#sdk) · [Command tests](#command-tests) · [Fitting](#fit) · [Packaging](#packages) · [Engine checks](#engines) · [Native players and browser](#native)

Use [the workflow at the revision under test](../.github/workflows/ci.yml) as the checklist for Windows, Linux and macOS. It provisions .NET 10 and Python 3.12. The project clears external package sources in [NuGet.Config](../NuGet.Config). Routine checks use the SDK and Python standard library. CI does not download game engines or model weights. Run the following from the repository root, checking each exit code and any reported skips.

<a id="sdk"></a>

### Managed SDK, CLI and bridge

```sh
dotnet restore GameCueAI.sln --configfile NuGet.Config
dotnet build GameCueAI.sln --no-restore -c Release
dotnet tests/GameAI.Tests/bin/Release/net10.0/GameAI.Tests.dll
python tests/integration.py
python tests/bundles.py
python tests/unity_kit.py
```

[GameAI.Tests](../tests/GameAI.Tests/Program.cs) is an executable. Check its group summary. A silent `dotnet test` discovery run is insufficient. It exercises managed decisions, validation, fallback, cancellation, stale replies, claims, receipts and motion. [Integration](../tests/integration.py) starts real CLI and Kestrel processes against temporary loopback fixtures on available ports. It checks HTTP contracts, tier changes, timeouts, malformed replies, media adapters and the Python client. Bundle and Unity kit tests use tiny fixtures for manifests, asset layout and rejection of bad inputs. None establish native inference quality.

<a id="command-tests"></a>

### Command grammar, object selection and permissions

Run these checks from the source root. The [generator](../tools/gamecue_fit/command_grammar.py) compares the embedded C# and GDScript rules without rewriting them. [Command language tests](../tests/command_language.py) check both development files and give standalone Stop precedence. They exercise 504 combinations of indirect speech, slots and permissions plus 96 refusal controls with and without an offer. These are regression checks.

```sh
python tools/gamecue_fit/command_grammar.py
python tests/command_language.py
```

- **Resolution.** [CommandReaderTests.cs](../tests/GameAI.Tests/CommandReaderTests.cs) runs in the [managed executable](#sdk). [command_reader.gd](../godot/tests/command_reader.gd) runs in [Godot integration](#engines). Each runs the [275 standard cases](../godot/tests/command_cases.txt) and [192 strict-reference cases](../godot/tests/command_strict_cases.txt) in both object orders. The 934 case executions per host test for dependence on insertion order. They reuse 467 development rows. Additional controls cover missing coordinates, ties and deceptive names.
- **Permission.** [LiveCommandSafety.cs](../tests/GameAI.Tests/LiveCommandSafety.cs) and [live_commands.gd](../godot/tests/live_commands.gd) exercise delivery, ticket lifetime, callback behavior and contested claims. The [Unity compile probe](../tests/unity_compile.py) also runs both C# suites on bundled Mono. Recheck permissions at confirmation and settlement.

<a id="local-replay"></a>

### Replay your own commands with .NET 10 and Godot 4.8

Use the [two-world, eleven-turn example](../examples/command-check.json) to learn the file format and check the connection. This **teaching example** supplies known answers. For unseen language, use a sealed project test. For contention and frame time, use [Scale](#scale). The local runner uses the .NET 10 SDK on PATH and a Godot 4.8 executable. Its .NET timings are separate from the Unity Mono study.

```powershell
$engine = '.artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe'
$report = Join-Path ([IO.Path]::GetTempPath()) ('gamecue-' + [guid]::NewGuid().ToString('N') + '.json')
python tests/check_commands.py
python tests/check_commands.py --dotnet --godot $engine
python scripts/check_commands.py examples/command-check.json --dotnet --godot $engine --max-differences 0 --min-exact 1 --report $report
python scripts/check_commands.py examples/command-check.json --dotnet --godot $engine --strict-reference
```

[The tests](../tests/check_commands.py) check separate labels, malformed inputs, row order, ticket state, zero denominators and target-only disagreements. Without host flags the live probe is skipped. With hosts selected it also checks that deliberately wrong labels trigger failure and that the report omits dialogue.

[The replay tool](../scripts/check_commands.py) accepts one host or both. For your own UTF-8 JSON, supply `worlds` and `turns`. Give each turn a unique `id`, `world`, `text` and optional `offeredVerb`. Map IDs to `verb/target`, `none`, `clarify` or `cancel` in `expected`. To keep the key separate, omit `expected` and supply `--labels` with the map file. The drivers receive neither the key nor your turn IDs.

By default permissions narrow the candidates first. With `--strict-reference` the host-visible referent is resolved first. If the nearest box cannot be painted, strict mode asks for clarification instead of substituting a farther box. Keep relevant visible alternatives in the observation. [Host setup](COMMANDS.md) explains the two choices.

Read `exact` alongside `route`. Two previews can agree on the route and disagree on the target. `pair` scores verb and target on requested actions. The report separates false previews, wrong verbs, wrong targets, cancellation recall and Ask P50/P95/P99 in µs. `--report` creates a fresh file with one-based error rows. Thresholds are optional. A requested minimum with no samples fails. `--max-differences` needs both hosts. Exit codes are 0 for a completed run meeting the selected gates, 1 for misses and 2 for invalid input or setup failure.

<a id="fit"></a>

### Training boundaries, generated data and regression cases

```sh
python tests/fit.py
python tests/adaptive_fit.py
python tests/turn_model.py
python tools/gamecue_fit/turn_model.py --check
python tests/turn_roles.py
python tools/gamecue_fit/turn_roles.py --check
python tests/scene_intent.py
python tools/gamecue_fit/scene_intent.py --check
python tests/motion.py
python tests/drafts.py
python tests/behavior.py
python tools/gamecue_fit/behavior.py --check
python tests/cuepack.py
```

- [Fit](../tests/fit.py) tests split leakage, vector contracts, duplicate votes and export integrity. [Adaptive Fit](../tests/adaptive_fit.py) checks teacher review, calibration, hard resource limits and repeat accounting.
- Text profiles, roles and [scene decisions](../tests/scene_intent.py) check deterministic generation, vetoes and positive controls. The same development vectors can be replayed by both runtimes. Reproducing a shipped table gives no new acceptance observations.
- The [literal prefilter](../tools/gamecue_fit/scene_prefilter.py) speeds up Scene's wording checks. At build time it finds short character sequences that a matching rule must contain. Of the valid choices it favors those present in fewer of the 4,316 training lines, without reading their labels. A hit lets the original rule run. A miss can skip that rule only when all alternatives have a required sequence. Unknown syntax falls back to the original check. Per-turn results stay local to one request. This index never identifies an object or authorizes an action.
- The guard suite runs 2,630 distinct prohibitions, 989 checks for reported speech, refusals and withdrawn instructions (15 overlap the first set), and 46 additional controls. For each indexed rule it independently tries the full expression on every line the prefilter would skip. The two host suites check the same reference rows against the generated code. The 3,665 rows include repeats and variations of templates. Treat them as regression coverage only.
- Motion, drafts, behavior and cue packs test curve import, authoring boundaries, quantized outputs and portable asset validation. Without `--engine` the cue pack test skips the actual scene runs.

Run [the evidence checks](#audit) separately. These additional checks validate panel construction and the E blind-label audit. Keep them on the evaluation side of a split.

```sh
python benchmarks/holdout07/build.py --check
python benchmarks/holdout07e/build.py --check
python benchmarks/holdout07e/audit/recompute.py
python benchmarks/interrupt07/build.py --check
```

<a id="packages"></a>

### Package boundaries

```sh
python tests/package_assets.py
python tests/store_addon.py
python tests/package_fitted.py
python scripts/package_press.py
python scripts/package.py
python tests/package_release.py
```

The first three check manifests, store layout and fitted exports with fixtures. The builders then write local files under `dist/<version>/` and can replace same-version developer packages. Use a disposable checkout for a clean reproduction. [The final test](../tests/package_release.py) inspects archive names, checksums, component versions, Unity metadata, Godot assets and the separation of acceptance evidence from Fit. Inspect the extracted packages too. The scripts do not publish a release.

<a id="engines"></a>

### Engine and device tests

For these Windows PowerShell examples, set `$engine` to the Godot 4.8 console executable and `$editor` to the installed Unity 2022.3 `Unity.exe`. Complete the .NET build first. Choose the rows that match your target.

```powershell
python tests/quickstart.py --engine $engine
python tests/godot_integration.py --engine $engine
python tests/store_addon.py --engine $engine
python tests/turn_model.py --engine $engine
python tests/win_budget.py
python tests/unity_compile.py --editor $editor
python tests/unity_smoke.py --editor $editor
```

| Test | What a pass establishes |
| --- | --- |
| [Quick start](../tests/quickstart.py) and [store install](../tests/store_addon.py) | The documented snippet runs and a blank project can load the add-on. Add `--kit $kit` to the quick start for an extracted fitted project. Add `--screenshots $newDir` to the store test for graphical evidence. |
| [Godot integration](../tests/godot_integration.py) | A temporary project checks bilingual UI, live scene decisions, stale clicks, interruptions, saves, claims, navigation, Studio and loopback failures. It also runs `benchmarks/crowd.py --engine $engine --test` and `tests/cuepack.py --engine $engine`. Avoid counting those twice. |
| Profile parity and Windows limits | The turn-model test compares Godot with Python. The Windows job test checks isolated CPU limits on a child process. Neither measures the performance of a rendered level. |
| [Unity compile](../tests/unity_compile.py) | Roslyn compiles the SDK, components, Studio and sample against the installed assemblies. Bundled Mono exercises managed code and a small substitute host for UI behavior. |
| [Unity Editor smoke](../tests/unity_smoke.py) | A licensed Editor imports a disposable project and runs editor checks. The [recorded attempt](VERIFICATION.md) stopped at licensing. Keep Editor, Play mode, exported Player, IL2CPP and device testing as separate results. |

<a id="native"></a>

### Native inference and shipped players

Use known local binaries and verified weights for these optional tests. The commands in this section **execute programs and may load models**. The archive commands above only recount observations.

- **Godot Windows x64.** Follow [the build and export procedure](BUNDLING.md). Point `$player` at a freshly extracted executable. Run [`python tests/verify_player.py --player $player --tier generate --storage packed`](../tests/verify_player.py) for a packed Review build. Match the actual tier and storage on other exports. For a fitted ferry player run [`python tests/verify_specialists.py --player $player`](../tests/verify_specialists.py). The verifiers isolate user data and exercise first load, reuse and recovery from damage to the disposable cache where applicable.
- **Unity Windows x64.** The [native overlay](../packages/com.lsm.gameai/README.md) needs prepared vendor files, a C++ toolchain and the managed developer packages. Run `python scripts/unity_native.py --editor $editor` in a fresh tree. Its `--check` mode **reruns real Mono inference** on an existing trusted build. `--compile-only` skips inference. Check cancellation, recovery and disposal in [the native probe](../tests/unity/NativeSmoke.cs). Build and verify the ZIP with `python scripts/package_unity_kit.py` then `python scripts/package_unity_kit.py --check`.
- **Browser.** With Playwright for Python and Edge already installed, use `python tests/playground.py $archive` on the actual Playground ZIP. Retain console and offline request failures. Check rendering and interaction separately from the native state assertions.

<a id="capture"></a>

## Record another run

Use a new output directory on every attempt. Preserve a failed first run and identify all later retries. For example, to remeasure the Windows crowd and the motion sampler with Godot 4.8, use the following commands. Crowd capture needs a working OpenGL display. The motion sampler runs headless.

```powershell
$work = '.artifacts/test-' + [guid]::NewGuid().ToString('N')
New-Item -ItemType Directory -Path $work
python benchmarks/crowd.py --engine $engine --out "$work/crowd"
python benchmarks/crowd.py --check "$work/crowd"
python benchmarks/motion.py --engine $engine --out "$work/motion.json"
```

For Rain House A–E use the [historical capture sources](../benchmarks/GROUNDED07.md) and matching four-thread CPU kit. [F](../benchmarks/SCENE07.md), [G](../benchmarks/REVISION07.md) and [H](../benchmarks/FOCUS07.md) require the pinned Godot 4.8 launcher and main executable together plus the Unity 2022.3.62f2c1 compiler and Mono. Recording G and H requires the respective baseline commits `355956c` and `34da6bc` in local Git. Use the source revision of the intended study. This H example uses `$work` from above. Its development mode uses older panel `holdout07d` and eight public interruption inputs. The replication supplies the published H review.

```powershell
python benchmarks/focus07.py --dev --engine $engine --editor $editor --out "$work/dev"
python benchmarks/focus07.py --capture --engine $engine --editor $editor --out "$work/replay" --blind benchmarks/results/2026-12-14-focus/blind.json
python benchmarks/focus07.py --check --out "$work/replay"
python benchmarks/focus_chart.py --write --evidence "$work/replay" --out "$work/replay.svg"
```

For Transfer [A](../benchmarks/TRANSFER07.md#record-a-fresh-study--重新采集), [B](../benchmarks/TRANSFER07B.md#capture--采集) and [C](../benchmarks/TRANSFER07C.md#capture--采集), follow the per-panel instructions in a clean copy. Each recorder reserves its default result directory and SVG. B and C extract their own baselines from Git. For [Scale](../benchmarks/SCALE07.md#reproduce--复现), `python benchmarks/scale07.py --export-inputs --out .artifacts/scale-inputs` produces a world, host inputs and a separate scoring key. Join the zero-based `row` IDs to the raw JSONL. Use the guide's fresh `--out` paths for new timings.

Replaying a public set is a replication. Among the earlier model studies, [cabin](../benchmarks/CABIN.md) uses the matching Fitted Kit. [Turn timing](../benchmarks/TURNS.md) and [the 110-turn run](SESSION.md) require a project with a decoder. The Fitted Kit lacks that decoder.

<a id="acceptance"></a>

## Test a game the planner has never seen

Suppose the new project is a theatre. Two costume trunks trade places between rehearsals. A request to bring the nearer trunk should follow the current actor's viewpoint. A recollection about moving it yesterday should leave both trunks alone. If the player changes their mind midway, the old confirmation must stop working. This small scenario exposes three distinct errors even if every object ID is valid.

1. **Decide what “new” means.** For a transfer test, reserve entire projects, target types and writing teams before fitting. Split related templates, translations, mirrored layouts, sessions and paraphrase families together. A new sentence in Rain House tests new wording. A new application with new rules tests transfer. If you fit on the new project's examples, report that adapted condition separately.
2. **Write the expected world change first.** For each stable case ID, specify language, starting inventory and layout, speaker and actor perspective, visible and reachable targets, pending ticket, expected response or target, allowed state delta and observation window. Include positive controls, ambiguous references, refusals, reported speech, mid-sentence repairs, object replacement, loss of visibility, expiry, timeout, double confirmation and interruption during travel.
3. **Separate development from evaluation.** Use training data to fit, validation to set thresholds and development cases to debug. Seal the acceptance inputs, labels, scoring script, build and model hashes, test order, thresholds and timing boundaries before evaluation. Have a second reviewer label the unlabelled cases. Check exact, normalized, masked and semantic overlap. Record ambiguities and exclusions before seeing predictions. Never use acceptance inputs to warm caches.
4. **Run the same cases on every configuration.** Use isolated profiles, identical scene resets and known CPU, thread, FPS and graphics settings. Alternate baseline and candidate order. Supply only observable inputs to the runtime. Preserve the first pass, including timeouts and failures. Retest startup, warm requests, exact repeats, long sessions and frame pacing separately. Compare each engine on its own budget.
5. **Verify effects, including a successful control.** Try stale and duplicate tickets. Check for movement or inventory changes without confirmation. Interrupt an ongoing action and continue stepping. Then confirm the replacement once and verify exactly one intended effect. Keep a direct Stop control independent of text interpretation.
6. **Report the denominator and the failures.** Give gains, losses and shared errors per host, tier, language, layout and action family. Include wrong targets, unsolicited previews, missed requests, false cancellations, stale effects, timeout counts, path sample sizes and P50/P95/P99. Report scripted, AI-written and consented human cohorts separately. Remove private dialogue, saves, paths and credentials from shared logs. After inspecting the answers, move this set to regression and reserve a new one for the next claim.

For directional commands, start from the [control/check schema](COMMAND-CHECKS.md). Run this source-build example after the .NET build, then replace both JSON files with your own matching pair.

```sh
dotnet tools/GameAI.Cli/bin/Release/net10.0/GameAI.Cli.dll check-control godot/data/edge/control.json godot/data/edge/checks.json --tier offline
```

The offline check verifies refusal and fallback behavior. Use `mustHalt` on cases that must stop before model inference. Test the intended model tier on the target device too. The CLI checks decisions without moving anything. Only the game can establish that a receipt matches the final world state.

Choose different projects for different risks. In an inventory game, count duplicate writes after a reconnect. In a museum guide, test names shared by two exhibits and compare the visitor's viewpoint with the guide's. In a team simulation, hide an object from only one actor and watch for information leaking across roles. These are **teaching examples**. For each external project, report its own vocabulary coverage, interaction failures, frame budget and results from consented sessions before drawing a wider conclusion.

<a id="advisory"></a>

### How to evaluate advice in an embodied simulation

**Covered in 0.7.** From the complete source tree run [the inspection example](../examples/inspection/README.md). The host must clarify duplicate names, revoke authority on replacement, lost visibility, cancellation or reload, and record a single mark despite duplicate settlement. Scripted observations and an in-memory log test timing and authority. This exercise excludes perception models and devices.

```sh
dotnet run -c Release --project examples/inspection --artifacts-path .artifacts/inspection07 -- --zh
```

**Comparing two advice policies**

This is a [future evaluation design](NEXT.md), outside the release results. Replay the same timestamped observations twice, once with the game's own policy and once with a reviewer offering advice. Give each actor only its own observations. Keep simulator ground truth for scoring. Introduce occlusion, delayed observations, object replacement and a stop request while a suggestion is in flight.

Record helpful corrections, regressions, unsupported references, response age, blocked proposals and time to stop. Discard late answers and reevaluate permissions against the current world. Keep the game in charge of effects. Test reviewer outages and verify that cancellation remains immediate. An offline proposal log evaluates advice in simulation. Physical actuation, device reliability and real-world safety are outside this test.
