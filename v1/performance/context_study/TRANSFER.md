# A3 · Does context help when only the story changes?

[中文](TRANSFER.zh-CN.md) · [A2 design](PROTOCOL.md) · [Scoring code](transfer.py)

A2 informed this design and is now development data. Before a new writer sees any material, record the SHA-256 printed by `transfer.py freeze`. Use the same 64-row [ballot](ballot.py) as A2, with scene, beat and tone IDs from both A1 and A2 excluded. A separate AI session from the same family judges the shuffled script without seeing the first ballot. Preserve disagreements. No human players participated. Keep the printed SHA-256 at each transition outside the study directory.

Use the A2 Godot CPU setup and its nominated gesture, gesture weights, fresh actors, partially simulated clock and masking. Every run uses the same local Qwen2.5 0.5B judge and only one permitted cosmetic candidate. Only the markers enter the project. The compiler sees the chosen fields independently as English words separated by spaces, never prose, pair IDs, reference votes, changes across rows or the factor under test.

| Arm | Table | Prompt | Compiler inputs |
|---|---|---|---|
| voice | GCVM1 | compact, voice-led | tone |
| prompt | GCVM2 | situation-led | tone |
| context | GCVM2 | situation-led | tone, plot and observed event |

The middle arm controls for changing both the instruction and the projection. All arms share a five-thousandths minimum voice margin. In GCVM2, every encoder must clear 30 thousandths in the same direction for a situation hint. Strong tone starts at 50 thousandths. These are cosine contrast cutoffs. The game still requires a fresh, allowed gesture and an affirmative worker vote.

1. First use English BGE Small and Nomic with the clustering prefix on Nomic. Then add Chinese BGE Small. Finally transfer to Qwen3 Embedding 0.6B alone. Use the Q8_0 files from the pinned swap study, four CPU threads, the same anchors, no per-group tuning. Rotate the starting arm each time. Seal all nine tables and projects before running the first one.
2. The primary comparison is **context versus prompt with the two development encoders**. Credit an improvement only if more pairs match both of the writer's choices, no additional unwanted lifts appear, both plot and observation contribute at least one correct pair, and both arms return every vote. Preserve every failure. The three-encoder and transfer rows are independent checks of that direction. They reuse the same scenarios.
3. Report individual and paired agreement, gains and losses, extra and missed lifts, other poses, calls without a reply, submission microseconds and background milliseconds for completed votes. Check that the local-only control never changes across arms. Compare with the second ballot separately. Nine runs are repeated measures on 32 synthetic pairs, never 576 independent situations.

Run `freeze`, `writer`, `seal`, `run` and `verify` in order. Pass `--study` each time and the last receipt with `--pin` after freezing. For the three build steps supply `--developer`, `--engine`, `--story` and `--runtime`. The seal also needs `--state` and `--transfer` for the two active deployments and a private `--cache`. The portable verification step needs only Python 3.11+. The 0.5B background worker is distinct from Qwen3, which only compiles a table.
