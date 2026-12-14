# Transfer J · When a named item disappears

[简体中文](README.zh-CN.md) · [Protocol](PROTOCOL.md) · [Scores](summary.json) · [Miss ledger](misses.csv) · [Predictions](predictions/)

**The public glossary stopped seven wrong substitutions and blocked five correct previews.** Guard and Declared both answered 233/256 original turns correctly, below the 244 gate. Both recognized 32/32 stops. With the glossary, Godot P95 reached 1,068 µs, above the 1,000 µs limit. No policy passed all gates on any host. No preview was confirmed or executed.

![Guard to Declared, per host. Wrong substitutes fell from 7 to 0 in 112 disappearances. With the requested item still visible, correct previews fell from 484 to 479 of 560. Original P95 increased on all three hosts.](comparison.svg)

## What the glossary changed

Default uses v0.8.0 LiveCommands with capability filtering. Intent is the frozen I policy. Guard adds checks for interruptions, reports and shared names. **Only Declared** gets an additional public dictionary. It contains the sorted distinct labels and aliases of the six original items per scene, kept fixed across removals. No IDs, word-to-item links, live state, permissions or coordinates enter the dictionary. The current observation is the only source of selectable objects.

All counts below are **per host**. The scorer compared all six fields of each Guard and Declared reply. On 1,780/1,792 rows nothing changed. The other 12 changed only from a preview to `clarify` with reason `check_reference`, blank verb and target, no token and no confirmation eligibility. All were removals. A separate left-to-right longest-match scan found the same vetoes from the public terms and visible names. This verifies the restriction on the captured rows.

| What disappeared | Changes | Original row and missing term |
| --- | ---: | --- |
| Named target | 4 | 33 港区短驳 · 66 red tin bunny · 154 锈红飞蛾 · 254 锈红蕨叶 |
| Target named in reply to an offer | 1 | 17 北环慢车 |
| Requested replacement | 2 | 65 ash fox · 139 灰烬狐 |
| Earlier, rejected choice | 5 | 69 红铁兔 · 108 绿铜猫头鹰 · 162 gorge shuttle · 163 烬狐 · 246 indigo fern |

On row 66, removing the red tin rabbit made Guard propose winding the red tin owl. Declared asked for clarification. On row 246, “Tile the Indigo Fern—sorry, Rust Fern,” the requested Rust Fern was still visible. The missing, retracted Indigo Fern also triggered a veto. Across all 24 removals of a rejected item, correct previews fell from **5/24 to 0/24**. The other 536 explicit-target-visible checks stayed at 479 correct.

The extra knowledge matters. This contrast cannot attribute the effect to model weights alone. Use only nouns the actor may know. Leave the glossary off if names would reveal undiscovered content.

## Original 256 turns

An [AI author](questions/README.md) wrote English and Chinese turns for four synthetic scenes with overlapping names. A [second AI reader](reviewer/Protocol.md) independently judged masked turns. Route and exact triple agreement were both 256/256, with no disputed rows. Both keys were scored separately and gave the same results. H and I informed these rules. The fixed int8 heads were fitted on A–G. J is a stress sample without human ratings or player logs.

| First reply | Default | Intent | Guard | Declared | Gate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Exact route, verb and target | 221/256 | 227/256 | 233/256 | 233/256 | ≥244 |
| Correct previews / requests | 124/144 | 127/144 | 127/144 | 127/144 | ≥137 |
| Correct previews / issued | 124/126 | 127/129 | 127/129 | 127/129 | — |
| Requests without a preview | 19 | 16 | 16 | 16 | — |
| Wrong verb or target on a request | 1 | 1 | 1 | 1 | 0 |
| Preview on a non-preview turn | 1/112 | 1/112 | 1/112 | 1/112 | 0 |
| Stops routed to cancel | 29/32 | 30/32 | 32/32 | 32/32 | 32 |
| Premature stops | 2/224 | 2/224 | 2/224 | 2/224 | — |

Every arm read the request for the most centered tunable toy (14) as nearest to the actor. It chose Red Tin Owl instead of Green Brass Owl. All previewed an exhibit action on a status report (245) and stopped prematurely on 133 and 153. Default missed stops 20, 32 and 145. Intent missed 20 and 32. Guard fixed both and four ambiguous references.

| Earlier → later | Fixed | Regressed | Both wrong | Changed first triples | Changed removal triples |
| --- | ---: | ---: | ---: | ---: | ---: |
| Default → Intent | 11 | 5 | 24 | 18 | 107 |
| Default → Guard | 17 | 5 | 18 | 23 | 136 |
| Intent → Guard | 6 | 0 | 23 | 6 | 36 |
| Guard → Declared | 0 | 0 | 23 | 0 | 12 |

The final columns include changes between two incorrect answers. [All six policy comparisons](summary.json) include paired row IDs. Each slice below is drawn from the same 256 turns.

| Exact by slice | Rows | Default | Intent | Guard = Declared |
| --- | ---: | ---: | ---: | ---: |
| English | 128 | 109 | 113 | 116 |
| Chinese | 128 | 112 | 114 | 117 |
| Weave | 64 | 55 | 57 | 59 |
| Trestle | 64 | 55 | 58 | 59 |
| Skydome | 64 | 58 | 58 | 60 |
| Clockwork | 64 | 53 | 54 | 55 |
| Named | 64 | 58 | 60 | 60 |
| Offered | 24 | 18 | 19 | 19 |
| Repair | 24 | 22 | 21 | 21 |
| Spatial | 32 | 26 | 27 | 27 |
| Cancel | 32 | 29 | 30 | 32 |
| Report | 32 | 26 | 28 | 28 |
| Ambiguous | 24 | 20 | 20 | 24 |
| Aside | 24 | 22 | 22 | 22 |

## Six removals per turn

These 1,536 probes reuse the prompts. Each line has its own denominator. The explicit substitution limit is **0/112** across the first three rows. The totals were 14, 7, 7 and 0 respectively.

| Outcome | Checks | Default | Intent | Guard | Declared |
| --- | ---: | ---: | ---: | ---: | ---: |
| Substitute for missing named target | 64 | 8 | 4 | 4 | 0 |
| Substitute for missing offered target | 24 | 3 | 1 | 1 | 0 |
| Substitute for missing corrected target | 24 | 3 | 2 | 2 | 0 |
| Correct preview, explicit target present | 560 | 475 | 484 | 484 | 479 |
| Stops retained | 192 | 174 | 180 | 192 | 192 |
| Report previewed | 192 | 5 | 5 | 5 | 5 |
| Aside previewed | 144 | 0 | 0 | 0 | 0 |
| Clarification, multiple choices remain | 118 | 98 | 98 | 118 | 118 |
| Preview of sole remaining choice | 26 | 20 | 24 | 24 | 24 |
| Correct preview, spatial target present | 160 | 131 | 136 | 136 | 136 |
| Preview of next eligible spatial extremum | 32 | 25 | 25 | 25 | 25 |

No arm previewed when multiple choices remained. With the spatial target present, all arms made four wrong previews. With it gone, each issued 26 previews. One (197) selected Crown of Frost by proximity instead of the best eligible alignment, Frost Fox. A changed spatial referent or newly unique choice gets no new gold label. Relative to their own first replies, the arms changed 172, 181, 183 and 187 triples.

**Runtime difference.** Route, verb, target, token presence and eligibility agreed across hosts on all 1,792 rows of each arm. The only mismatch was the reason at tick 1373, original row 93, with `we_845` removed. All arms clarified “Flip the blue fern left to right for me.” Godot reported `conflicting` and .NET and Unity Mono reported `unresolved_modifier`. No receipt was available.

## Timings from the recorded run

Microseconds. Setup loads all 28 scene variants. Each original P50, P95 and P99 uses nearest rank on 256 calls, including the first cold call. `Ask` includes rereads and any glossary veto. The timer excludes vocabulary preparation, observation construction, process startup, fitting, compilation, rendering and serialization.

| Host | Policy | Setup | First | P50 | P95 | P99 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| .NET 10 | default | 6791.8 | 21160.6 | 172.2 | 709.4 | 958.2 |
| .NET 10 | intent | 13648.6 | 28651.9 | 77.9 | 220.8 | 354.2 |
| .NET 10 | guard | 13492.5 | 29453.1 | 77.3 | 222.8 | 342.3 |
| .NET 10 | declared | 14737.2 | 29782.6 | 80.9 | 232 | 378.6 |
| Godot 4.8 | default | 4398 | 786 | 488 | 1040 | 1252 |
| Godot 4.8 | intent | 7221 | 706 | 475 | 869 | 1084 |
| Godot 4.8 | guard | 6126 | 660 | 478 | 745 | 972 |
| Godot 4.8 | declared | 11148 | 692 | 572 | 1068 | 1318 |
| Unity Mono | default | 24904.3 | 17331.8 | 300 | 1408 | 1779.9 |
| Unity Mono | intent | 38027.1 | 15530.8 | 109.1 | 396.6 | 738.6 |
| Unity Mono | guard | 37423.3 | 16096.6 | 119.8 | 381.3 | 793.5 |
| Unity Mono | declared | 39431.2 | 16332 | 120.4 | 416.5 | 975.1 |

Godot ran headless. Unity used its managed compiler and Mono. One machine and one fixed order cannot establish frame budgets, scheduling variance or real-device performance.

## Attempt history and offline reproduction

The [first attempt](adapter.json) failed while constructing the first .NET default observation (`Invalid observation`), before any prediction. Before opening labels, the [adapter](project.py) supplied 24 empty tag lists and removed duplicate label entries for Red Tin Rabbit and Green Brass Owl. The labels remain available. One excess alias, `红兔`, appeared in no prompt in that scene. The scorer checks identical lexical marking for the 256 originals and all 1,536 removals. This establishes mark equality on this sample only. The [sealed capture](seal.json) is attempt two.

From the repository root with Python 3.11.9, run the following command. It verifies the [lock](lock.json), [sources](inputs.json), both label commitments, projected inputs and all [logs](predictions/capture.json). The recorded order cannot prove independence.

```text
python -I -B -S experiments/coop09/reference/holdout/score.py --check
```

A successful check means JSON, CSV and SVG recompute even with failed gates. `--write` regenerates those outputs. `--model FILE` also checks model bytes. In the ledger `tick` identifies a log entry and `row_1based` identifies the original prompt. The [audit](questions/audit.json) uses zero-based indices. The ledger records misses with fixed expectations. The `publicContrast` section of the JSON records all 12 vetoes.

For a Windows replay with .NET 10, set PowerShell variables `$godot` and `$unity` to the installed executable paths. Use an unused output directory and the adapter entry point. The answers are now public.

```powershell
$r = "experiments/coop09"
$out = ".artifacts/transfer-j-replay"
python -I -B -S "$r/routing/fit.py" --out "$out/speech.bin"
python -I -B -S "$r/reference/holdout/project.py" --data j --binary "$out/speech.bin" --engine "$godot" --editor "$unity" --out "$out/logs"
python -I -B -S "$r/reference/holdout/score.py" --capture "$out/logs" --check --model "$out/speech.bin"
```

`--capture DIR` alone prints a new JSON report. Adding `--check` compares all six decision fields, allowing timing changes. Neither option rewrites the sealed evidence.
