# A3 · Can the story change a gesture on the same line?

[中文](TRANSFER.zh-CN.md) · [A2](README.md) · [Preregistered comparison](../../performance/context_study/TRANSFER.md) · [New situations](a3/contexts.tsv) · [Scores](a3/summary.json) · [A4 · Observed change](EPISODES.md)

**The primary comparison failed.** Lin sees the heel of a loaf and says, “That bit's for Dad.” In one scene she's showing a new apprentice the family routine. In the other she's baked for the first time since her father died. Both raters wanted Lin to lift a finger in the first scene and keep still in the second. The two-encoder system kept still both times. The guide on the ice reacted the same way to a whale opening its eye and a skater about to blow a horn. See [rows G01–G04](a3/two-context-run.tsv).

![Pairs matching the writer for each change in plot, observation and tone, with extra lifts shown separately](transfer.svg)

## What changed

- The primary comparison used English BGE Small and Nomic v1.5. With the prompt held constant, adding plot and observation cues cut complete pairs from 15 to 14. It fixed one pair and lost two. Extra lifts rose from one to three and observations stayed at 0/8.
- Adding Chinese BGE Small left all plot and observation pairs unresolved. Using Qwen3 Embedding 0.6B on its own to build the table raised complete pairs from 15 to 17. Extra lifts also rose from three to six. That tradeoff does not support enabling scene cues by default.
- Information went missing before the background decision. The two encoders left 34 of 40 observation tags and 26 of 40 plot tags undecided. The worker still saw the words in the markers. A question mark in [the table](a3/two-context.tsv) means that particular cue supplied no direction. The full vignette was only available to the raters. This comparison cannot isolate whether the problem lies in the markers, their compilation, or the worker.

## Raw records and timing

Each Godot run started a fresh local CPU worker using Qwen2.5 0.5B. `voice` used tone alone. `prompt` changed the instructions and still used only tone. `context` used those same new instructions with plot and observation cues added. All nine runs returned 64 replies and no third poses. Submission measures the time until control returns to the game. The background time covers the wait for a decision while the base animation can continue. Neither value measures when a player sees the completed gesture.

| Run | Rows /64 | Pairs /32 | Extra lifts | Missed lifts | Submit p95 (µs) | Reply p95 (ms) |
|---|---:|---:|---:|---:|---:|---:|
| [two-voice](a3/two-voice-run.tsv) | 47 | 15 | 1 | 16 | 571 | 161 |
| [two-prompt](a3/two-prompt-run.tsv) | 47 | 15 | 1 | 16 | 614 | 142 |
| [two-context](a3/two-context-run.tsv) | 46 | 14 | 3 | 15 | 628 | 192 |
| [three-voice](a3/three-voice-run.tsv) | 48 | 16 | 1 | 15 | 576 | 128 |
| [three-prompt](a3/three-prompt-run.tsv) | 48 | 16 | 1 | 15 | 567 | 136 |
| [three-context](a3/three-context-run.tsv) | 47 | 15 | 2 | 15 | 611 | 135 |
| [transfer-voice](a3/transfer-voice-run.tsv) | 48 | 16 | 2 | 14 | 583 | 128 |
| [transfer-prompt](a3/transfer-prompt-run.tsv) | 47 | 15 | 3 | 14 | 601 | 129 |
| [transfer-context](a3/transfer-context-run.tsv) | 48 | 17 | 6 | 10 | 589 | 133 |

The habit-only control matched across all nine runs on non-timing fields. It scored 32/64 rows and 4/32 pairs, with two extra lifts, 27 misses and six other poses. The writer and a separate reviewer from the same AI family agreed on all 64 preferences. Every run reused the same 32 synthetic pairs. Counting them as 576 independent examples would inflate the sample. This measures one cosmetic gesture. It says nothing about player preference, command accuracy or changes to game state.

## What the earlier trials looked like

These are all completed two-encoder development replays on A2. The trials explored scene thresholds and how to resolve conflicting signals. The fifth replay looked best on known data. It did not carry over. The table records development history outside the sealed A3 trial.

| Replay | Rows /64 | Pairs /32 | Extra lifts | Missed lifts | Reply p95 (ms) |
|---|---:|---:|---:|---:|---:|
| 1 | 47 | 15 | 4 | 13 | 107 |
| 2 | 51 | 19 | 4 | 9 | 277 |
| 3 | 49 | 17 | 3 | 12 | 116 |
| 4 | 50 | 18 | 3 | 11 | 118 |
| 5 | 52 | 20 | 1 | 11 | 115 |

## Recompute

Run from the repository root. The first command checks the ballots, cases, tables, run logs and scoring method before recomputing every count. The second compares both charts against the result. Neither needs model weights.

```sh
python -ISB -X utf8 v1/performance/context_study/transfer.py verify --study v1/evidence/acting/a3 --pin 150ddd5cf8c02ae26386746e085ac48eff11c4262ffb25c784663d3e5c426232
python -ISB -X utf8 v1/performance/context_study/transfer_chart.py
```
