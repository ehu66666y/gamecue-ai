# A4 · When does the last observation help?

[中文](EPISODES.zh-CN.md) · [A3](TRANSFER.md) · [Preregistered comparison](../../performance/context_study/EPISODES.md) · [Episodes](a4/contexts.tsv) · [Scores](a4/summary.json)

**The primary comparison failed.** A character can notice a shift and respond at the right time. The same mechanism can interrupt a gesture the character should keep. Start with current context. Treat relative change as an opt-in experiment.

At a lantern stall, small talk turns into a negotiation. The seller explains that the price includes oil. Comparing the moment with the earlier chat adds a finger lift that both raters wanted. At a baking contest, a judge goes from announcing rules to breaking a tie. She repeats the local ingredients rule in the same firm voice. Both raters still want emphasis, but comparing the moments suppresses the lift. Look for the `review` rows of G31 and G27 in the [current-context trace](a4/two-absolute-run.tsv) and the [change trace](a4/two-change-run.tsv).

![Matches by preference change and stability, total matches, and extra lifts](episodes.svg)

## Why did one more match still fail?

The primary comparison used English BGE Small and Nomic v1.5 to compile the tables offline. The two versions matched the author on the same 52 episodes and missed on the same nine. Accounting for change fixed two decisions and broke one. **Matches on stable preferences fell from 30/32 to 29/32. That violates a condition set before authoring.** Both versions added five unwanted lifts. Every request received a reply.

| Table encoders | Input | Changed | Stable | Total | Extra / missed lifts | Submit P95 | Reply P95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BGE EN + Nomic | Current | 23/32 | 30/32 | 53/64 | 5 / 6 | 0.539 ms | 114 ms |
| BGE EN + Nomic | With change | 25/32 | 29/32 | 54/64 | 5 / 5 | 0.609 ms | 124 ms |
| Plus BGE ZH | Current | 23/32 | 31/32 | 54/64 | 4 / 6 | 0.567 ms | 126 ms |
| Plus BGE ZH | With change | 26/32 | 29/32 | 55/64 | 4 / 5 | 0.531 ms | 143 ms |
| Qwen3 Embedding 0.6B | Current | 23/32 | 29/32 | 52/64 | 7 / 5 | 0.505 ms | 120 ms |
| Qwen3 Embedding 0.6B | With change | 24/32 | 27/32 | 51/64 | 8 / 5 | 0.558 ms | 119 ms |

## What does this measure?

- **What did the character see?** Each episode starts from scratch. The character witnesses a moment in silence, then speaks six seconds of game time later. The input uses plot, observation and tone tags. The model never sees the bilingual descriptions, dialogue or votes. Only the second moment counts. Each reviewed cue nominates one possible finger lift. The score checks its weight 80 ms into the gesture.
- **Who wanted that gesture?** Two AI raters from the same model family gave [author preferences](a4/author.tsv) and [independent ratings](a4/review.tsv). They agreed on 63/64 earlier preferences and 64/64 current preferences. We kept every case. All six runs reuse the same 64 deliberately balanced synthetic episodes. Player preferences remain unmeasured.
- **Will it fit in a frame?** Godot on Windows used the same Qwen2.5 0.5B Q4_K_M background worker on CPU. The time to return control excludes loading, table compilation and the earlier observation. The wait for the reply includes polling. Keep the game loop moving and skip stale gestures. These gestures cannot authorize gameplay effects. The local habit control matched 46/64, with six nods counted as misses.
- **Can I check the result?** From the repository root, the first command verifies inputs, both ballots, all six traces, matching controls and the summary. The second checks both charts. Neither requires model weights. See the [file ledger](a4/SHA256SUMS.txt) and [initial freeze](a4/freeze.json).

```sh
python -ISB -X utf8 v1/performance/context_study/episodes.py verify --study v1/evidence/acting/a4 --pin 1943feb9df5beb10a4e624f3a2a6e82973386a905778954312a95b2e29b51016
python -ISB -X utf8 v1/performance/context_study/episode_chart.py
```
