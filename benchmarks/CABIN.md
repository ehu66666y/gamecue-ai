# Rain House validation / 雨夜小屋验收

Windows x64 · Godot 4.8 · 2026-12-13 · LSM · [Integration guide / 接入](../docs/INTERACTIONS.md)

The game keeps manual confirmation. Two self-descriptions on the second set still produced concrete proposals. There were no unconfirmed effects in the language tests. Questions and missed commands remain in the raw data.

## Speech / 语言输入

| 32 cases per row | Rules | Rules + optional BGE | Wrong concrete proposals with retrieval | Retrieval calls → shortlists | Mixed p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Initial / 初测](results/2026-12-13-cabin/initial.json) | 18 | 19 | 3 | 5 → 1 | 11.223 ms |
| [Reused cases / 同题回归](results/2026-12-13-cabin/records.json) | 31 | 31 | 0 | 2 → 0 | 7.451 ms |
| [New cases / 第二组](results/2026-12-13-cabin/followup.json) | 28 | 28 | 2 | 3 → 0 | 12.634 ms |

1. [First set](cabin-generalization.json) and initial implementation were captured in `23d0057`. The [initial vocabulary](results/2026-12-13-cabin/initial-recipe.json) and [adapter](results/2026-12-13-cabin/initial-world.gd) are archived. One extra clarification was correct with retrieval.
2. After reviewing these errors we changed the scene vocabulary and tagged the red umbrella in the cabinet at `f4a87f6`. This included negation, reported speech, object attributes and new expressions. The improved score on repeated inputs is a regression result. The failed phrase “点炉取暖吧” contains a second verb match.
3. [Second set](cabin-followup.json) was committed in `c851a40` after the changes and before evaluation. It has 16 Chinese and 16 English cases from the developer workflow, with AI assistance. No player study, external annotation or blind human evaluation was conducted. This small set estimates behavior in one scene.

第二组中，“我打算去门口透透气”和 “I plan to get the red umbrella” 触发了错误的具体目标建议。16 条不应提议的输入中误提议 2 条。另有 2 条请求漏识别。系统没有自行移动或交付。新的 32 条中，BGE 被调用 3 次，均未达到阈值。最后的 28/32 是规则命中，不能归功于模型。另有两个专门用于验收 Windows 包的中英文语义短句，均已在实际 BGE 上返回澄清列表，不计入这张表。

Each probe runs once per mode. A match means the exact target ID, `clarify` or `none`, including correct refusals. A correct clarification checks the state, not the quality of a conversation. A wrong concrete proposal is any different, nonempty target. The uncapped headless measurements include observation, rule resolution and any optional call through the CPU embedding provider. P95 uses the 31st sorted sample of 32. It is a mixed response time, not standalone neural inference latency or a frame budget guarantee. No training was performed. The model is the primary BGE encoder in the prior [reference manifest](results/2026-12-13-specialists/live/limits.json). The threshold of 0.60 was chosen on separate exploratory phrases before both sets.

## Simulation / 物理与状态

[36 authored examples](cabin-inputs.json) were exercised under two layouts with different instance IDs. These 72 checks are development regressions. There were 230 Godot assertions in total, including these checks and the physics sweep. Both layouts use the same vocabulary. No labels were needed to add the new instances.

| 8 combinations of lock, dampness and obstruction | Succeeded | Blocked before dispatch | Failed during movement |
| --- | ---: | ---: | ---: |
| Deliver red umbrella / 送红伞 | 4 | 4 | 0 |
| Warm stove / 点炉 | 4 | 4 | 0 |
| Reach exit / 到门口 | 4 | 0 | 4 |

The test compares each receipt with actual inventory count, stove state and final position. It also inserts an obstacle after departure. The [21-step trace](../examples/cabin/replay.json) was replayed twice in separate launches with identical results. The room uses a 2D body and straight travel. The stove and lock are host logic. The engine does not simulate combustion or arbitrary navigation. These tests cover a desktop simulation only.

每条原始记录按三部分存储。日志中的 `world` 是测试端真值，不能作为角色的感知输入。

- `sweep.records.physics` contains rows of [mask, target, state, reason, inventory count, lit, arrived, steps]. Mask bits 1, 2 and 4 mean locked, wet and obstructed.
- `sweep.records.language` uses [alternate layout, zero-based case, expected, actual, microseconds]. The two layouts repeat the same requests.
- `trace` records each step. `probes` uses [mode, zero-based case, expected, actual, microseconds, searched, model returned candidates]. All timings exclude startup.

## Reproduce / 离线复核

```powershell
python benchmarks/cabin.py --check
python benchmarks/cabin.py --engine $engine --kit $kit --phase followup --out .artifacts/cabin-rerun.json
python benchmarks/cabin.py --check --phase followup --out .artifacts/cabin-rerun.json
```

The first command needs Python 3.11+ only. For a fresh run, use the verified Godot 4.8 console binary and a trusted extracted Windows Fitted Kit with the matching runtime and weights. The collector runs executable native code from that kit in a temporary project. Compare metadata before interpreting extra runs. The check covers source hashes, sample IDs, labels, state deltas and timing summaries. A source update warrants a new capture.
