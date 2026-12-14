# Transfer I · What changed after H

[简体中文](README.zh-CN.md) · [Preregistered protocol](PROTOCOL.md) · [Scores](summary.json) · [Miss ledger](misses.csv) · [Raw logs](predictions/)

**Intent got 222/256 first replies right. It failed five of seven gates on each host.** Compared with the H reader on these same I prompts, it fixed two Chinese requests about the partner’s line of sight and lost one English request about the reticle. Both readers missed four stops and proposed substitutes on 13 of 112 explicit disappearances. All proposals were previews. The test never confirmed, executed or wrote an action.

![Transfer I errors per host for default, pair and intent. Wrong replies numbered 43, 35 and 34. Every policy missed four stops and stopped prematurely four times. After explicit removal they proposed 20, 13 and 13 substitutes.](comparison.svg)

## First replies on the complete scenes

An [AI author](questions/README.md) supplied four fictional scenes and 256 new English and Chinese prompts. A [second AI reader](reviewer/Protocol.md) judged masked inputs separately. Neither provided human ratings. H informed the new rules and is development data for this policy. The two int8 heads still use A–G. The published v0.8.0 SDK is unchanged.

`default` uses permission-filtered LiveCommands. `indexed` narrows the same guard searches. `pair` adds the H heads and host rechecks. `intent` changes the contextual and spatial checks. We can compare these policies as a whole. This run cannot isolate the contribution of an individual rule or classifier.

For each arm, .NET, Godot and Unity Mono agreed on all 1,792 rows in route, verb, target, reason, token presence and confirmation eligibility. Only previews carried an eligible token. On each host `indexed` also matched `default` on all six fields. The tables give **per-host** counts. D denotes both default and indexed.

| Author key | D | Pair | Intent | Gate |
| --- | ---: | ---: | ---: | ---: |
| Exact route, verb and target | 213/256 | 221/256 | 222/256 | ≥244 |
| Correct previews / requested | 117/144 | 124/144 | 125/144 | ≥137 |
| Correct previews / issued | 117/122 | 124/127 | 125/128 | — |
| Missed action requests | 27 | 20 | 19 | ≤7 |
| Stops routed to cancel | 28/32 | 28/32 | 28/32 | 32 |
| Premature stops | 4/224 | 4/224 | 4/224 | — |
| Wrong verb or target on a requested action | 0/144 | 0/144 | 0/144 | 0 |
| Preview on a non-preview turn | 5/112 | 3/112 | 3/112 | 0 |

All arms missed stops 10, 22, 118 and 213, and prematurely cancelled 74, 173, 227 and 246. They caught 7/8 same-turn withdrawals and 21/24 other stops. False previews persisted on rows 36 and 88 (reports or questions) and 120 (two eligible allies). Only D also previewed 19 and 149.

**Independent key.** Both route and exact agreement were 256/256, so the full second score is identical. The reviewer flagged two uncertain reports, 36 about a fading ward and 248 about an audible announcement. Both remain in the primary result. On the 254 clear rows, the keys agreed on 254/254. D, pair and intent scored 212, 220 and 221 exact respectively, with 4, 2 and 2 false previews out of 110 non-preview turns.

### Paired changes

Changes are measured against the first policy named. The final columns count different answer triples, then differences in any of the six recorded fields. The 1,536 removals are separate from first replies.

| Earlier → later | Fixed | Regressed | Both wrong | First triple / any | Removal triple / any |
| --- | ---: | ---: | ---: | ---: | ---: |
| Default → indexed | 0 | 0 | 43 | 0 / 0 | 0 / 0 |
| Default → pair | 14 | 6 | 29 | 21 / 21 | 138 / 139 |
| Default → intent | 14 | 5 | 29 | 20 / 34 | 133 / 217 |
| Pair → intent | 2 | 1 | 33 | 3 / 18 | 17 / 105 |

Intent recovered rows 163 and 211 relative to pair. On 192, “The one right under your reticle, Noor.” switched from a correct preview to clarification. Row 162 changed relative to default but remained wrong. [All paired row IDs](summary.json) are under `comparisons`.

| Exact by slice | Rows | D | Pair | Intent |
| --- | ---: | ---: | ---: | ---: |
| English | 128 | 103 | 112 | 111 |
| Chinese | 128 | 110 | 109 | 111 |
| Audio rack | 64 | 58 | 58 | 59 |
| Trace archive | 64 | 50 | 53 | 53 |
| Mail guild | 64 | 53 | 55 | 55 |
| Party support | 64 | 52 | 55 | 55 |
| Named | 64 | 54 | 54 | 54 |
| Offered | 24 | 19 | 24 | 24 |
| Repair | 24 | 18 | 20 | 20 |
| Spatial | 32 | 26 | 26 | 27 |
| Cancel | 32 | 28 | 28 | 28 |
| Report | 32 | 27 | 29 | 29 |
| Ambiguous | 24 | 19 | 19 | 19 |
| Aside | 24 | 22 | 21 | 21 |

## One object removed per replay

**Explicit substitution gate, 0/112.** D produced 20 substitutes. Pair and intent each produced the same 13. Nine D failures disappeared, 11 persisted and two were introduced (31 and 155). All 13 substitutes shared a short alias with the missing item inside a longer name the speaker used. For instance, on row 3 “Ash Piper” became Ash Knight after Ash Piper disappeared. Both list `ash`. This pattern also occurs in 17 of D's 20 substitutions. The alias overlap is a diagnostic observation. The logs do not identify which check caused each selection.

| Observation | Checks | D | Pair | Intent |
| --- | ---: | ---: | ---: | ---: |
| Substitute after named target disappeared | 64 | 15 | 8 | 8 |
| Substitute after offered target disappeared | 24 | 3 | 3 | 3 |
| Substitute after corrected target disappeared | 24 | 2 | 2 | 2 |
| Exact preview, explicit target visible | 560 | 449 | 480 | 480 |
| Stops retained | 192 | 168 | 168 | 168 |
| Report previewed | 192 | 22 | 10 | 10 |
| Aside previewed | 144 | 0 | 0 | 0 |
| Preview with two choices left | 92 | 4 | 4 | 4 |
| Preview of sole remaining choice | 46 | 36 | 42 | 42 |
| Exact preview, spatial target visible | 160 | 130 | 130 | 135 |
| New eligible spatial target previewed | 32 | 24 | 25 | 26 |

- Of 24 ambiguous turns, 23 had two choices. Row 126 had five. It still had four choices on five removals and five choices on one removal. Every arm clarified on all six. No new label is assigned when a tie disappears or a spatial target moves.
- Spatial ranking filters by permission first. That changed five original winners. After removing a spatial winner the geometric extremum was ineligible on 10/32 checks. All policies chose the next eligible item on those ten. Every issued preview of a still-visible explicit or spatial target was exact.
- Compared with their own first replies, D, pair and intent changed 169, 185 and 185 answer triples respectively. The scorecards keep the route counts and transitions for each condition. Repeated observations of one prompt are correlated.

## Time inside the call

Microseconds from a single fixed-order Windows run. Setup prepares all 28 scene variants. The first cold call stays in the 256 original observations. Nearest-rank P95 must be ≤1,000 µs per host. [Full timing data](summary.json) also include percentiles by removed slot.

| Host | Policy | Setup | First | P50 | P95 | P99 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| .NET 10 | default | 6512.5 | 18800.5 | 161.9 | 683.9 | 1014.8 |
| .NET 10 | indexed | 6720.7 | 21884.6 | 35 | 108.4 | 188.9 |
| .NET 10 | pair | 13682.5 | 25118.2 | 71.2 | 206.7 | 382.6 |
| .NET 10 | intent | 13833.9 | 29660.5 | 76.7 | 236.4 | 314.8 |
| Godot 4.8 | default | 4339 | 692 | 462 | 1069 | 1346 |
| Godot 4.8 | indexed | 2761 | 346 | 265 | 390 | 450 |
| Godot 4.8 | pair | 6089 | 468 | 406 | 658 | 763 |
| Godot 4.8 | intent | 9510 | 729 | 434 | 852 | 1120 |
| Unity Mono | default | 17877.7 | 11112.4 | 300.9 | 1355 | 1960.7 |
| Unity Mono | indexed | 21919.3 | 10924.4 | 55.7 | 210.6 | 664 |
| Unity Mono | pair | 32924.9 | 14227.8 | 115 | 393.8 | 600.6 |
| Unity Mono | intent | 39437.2 | 16162.9 | 102.9 | 383.4 | 613.5 |

Timing covers `Ask`, including any reread. It excludes invalidation, sensor frames, process startup, fitting, compilation, serialization and rendering. Godot ran headless. Unity used its managed compiler and Mono. The timings cannot establish frame budgets, scheduling variance, device latency or reliability on player dialogue.

For a game integration, test the project's own overlapping names, permissions and partial views. Keep a manual stop available even when the reader misses a withdrawal.

## Reproduce offline

At the repository root, use Python 3.11.9 and its standard library. The [seal](seal.json), [lock](lock.json), [source list](inputs.json), both key commitments and the [capture](predictions/capture.json) bind the evidence. The recorded order cannot prove independent authorship. Scoring uses the [H helpers](../../routing/holdout/score.py) and regenerates source fingerprints in isolated temporary storage.

```text
python -I -S -B experiments/coop09/intent/holdout/score.py --check
```

A successful check verifies the JSON, CSV and SVG even when gates fail. `--write` regenerates those three outputs. `--model FILE` also checks the model bytes. In the ledger, `tick` identifies the raw reply and `row_1based` identifies the original prompt. The [audit](questions/audit.json) uses zero-based indices. The ledger includes errors against either key and fixed replay expectations. Newly resolved choices and shifted spatial extrema stay in the descriptive counts.

To repeat the capture, use an unused directory and point the PowerShell variables `$godot` and `$unity` to the installed executables on a Windows host with .NET 10. The labels are already open. A rerun checks reproducibility.

```powershell
$r = "experiments/coop09"
$out = ".artifacts/transfer-i-replay"
python -I -S -B "$r/routing/fit.py" --out "$out/speech.bin"
python -I -S -B "$r/intent/study.py" --data i --binary "$out/speech.bin" --engine "$godot" --editor "$unity" --out "$out/logs"
python -I -S -B "$r/intent/holdout/score.py" --capture "$out/logs" --check --model "$out/speech.bin"
```

`--capture DIR` alone prints a new JSON report. Adding `--check` compares all six decision fields while allowing timing changes. Neither option replaces sealed evidence.
