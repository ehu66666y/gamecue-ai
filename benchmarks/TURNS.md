# Dialogue, grounding and KV cache / 插话与指代实测

**2026-12-13 · Windows x64 · Godot 4.8 · local CPU · LSM**. Open the [play guide](../docs/COMPANIONS.md) or [summary](results/2026-12-13-turns/summary.json). All prompts are authored tests. No player logs are included.

## What failed? / 新题先看哪里出错

| Set | Strict matches | Wrong previews | Unconfirmed effects | Lost pending offers during asides |
| --- | ---: | ---: | ---: | ---: |
| [42 development prompts](turns-inputs.json), [first run](results/2026-12-13-turns/first.json) | 37/42 | 0 | 0 | 0/22 |
| [Same 42 after changes](results/2026-12-13-turns/reused.json) | 40/42 | 0 | 0 | 0/22 |
| [32 more prompts](turns-followup.json), [first exposure](results/2026-12-13-turns/followup.json) | 29/32 | 0 | 0 | 0/15 |
| [Same 32 after changes](results/2026-12-13-turns/budgets.json), four threads, uncapped | 32/32 | 0 | 0 | 0/15 |
| Same 32, no model | 24/32 | 0 | 0 | 0/15 |

The second set was committed with the initial implementation in `60b4704` before its first run. It came from the same developer. Neither set is an independent player study. Interpret “unknown” as a correct abstention only when explicitly labeled. A mismatch between an acknowledgement and silence still counts as a miss. “Near” and “far” label the winning object relative to Mei in the fixture. The player stands on the opposite side. A mixed utterance may answer a question but cannot approve movement.

- 首轮 42 句有五次不一致，包括误取消“去不去？”。修正后仍有两次多余回应。对“我打算去门口透透气”和“I plan to get the red umbrella”，玩家只是陈述计划，预期无回应，小梅说她会等候。两次均未提出移动。
- 另 32 句首次漏掉“选靠你那边的”、英文比较级“nearer”的问句和“明儿早吃点啥好”。扩充关系词、归一化口语后同题通过。新题首测错误率为 3/32，即 9.375%。不可用同题满分推断真实玩家准确率。
- 每句开始时小梅等玩家在两把伞中选择。测试先用原始房间处理相同输入，记录 `previousState`，重置后再走新适配器。只计后者从输入到答复或建议的耗时，含等待模型的回调，不含绘制、打字、模型启动、玩家确认与移动。旧路径可能已预热向量检索。检查动作状态、背包、炉火、坐标与原有提议编号。另有 52 项场景与边界断言覆盖超时、读档相关失效、送柴、手动接管及同物品争用。

## Where the time went / 低算力回放

The [capped runs](results/2026-12-13-turns/budgets.json) pin the game process tree to separate physical cores with one allowed logical processor per core. A Windows Job Object also caps cycles. Threads match that budget. Each row replays the same revised 32 cases at a 60 FPS cap twice in separate processes. Timings below use milliseconds. P95 uses nearest rank.

| CPU budget | Cold matches | Two cold-path callbacks | Idle prefill | Two callbacks after prefill | Warm matches | Warm direct P95 (20) | Warm retrieval P95 (10) |
| ---: | ---: | --- | ---: | --- | ---: | ---: | ---: |
| 1 | 30/32 | 304.1, 310.9 | 600.8 | 96.1, 89.4 | 32/32 | 0.133 | 27.149 |
| 2 | 30/32 | 311.9, 307.0 | 313.8 | 49.8, 49.1 | 32/32 | 0.143 | 18.975 |
| 4 | 32/32 | 179.2, 32.7 | 171.1 | 26.9, 26.2 | 32/32 | 0.133 | 16.244 |

“Cold” starts without the relation prefix. Subsequent requests may reuse a successful first fill. The 300 ms deadline rejects late results. A game-frame callback can be observed after that deadline. The two slow examples per run are too few for a tail estimate. Prompt prefill was timed separately after loading. The first cached load of the model files on a player device has different costs. CPU limits do not reproduce mobile memory, thermals or GPU capability.

## One forward pass / 只给候选含义打分

The same Qwen2.5-0.5B-Instruct Q4_K_M decoder processed [20 phrases](reader-inputs.json) in four blocks, caching off, on, on, off. Each comparison covers 40 calls per setting, four CPU threads. Medians cover inference including tokenization and Godot interop. The cache-on block includes the initial miss. These are classifier timings, not dialogue generation speed.

| Method | Cache off median / P95 | On median / P95 | First fill | Hits |
| --- | --- | --- | --- | --- |
| [Five alternatives](results/2026-12-13-turns/five-way.json) | 195.42 / 205.86 ms | 25.26 / 32.51 ms | 199.21 ms | 39/40 |
| [Two alternatives](results/2026-12-13-turns/binary.json) | 170.22 / 178.84 ms | 24.95 / 31.66 ms | 170.92 ms | 39/40 |

The [five-way prompt](results/2026-12-13-turns/five-way-config.json) put “递给我离它近的那一把” in the farthest category. One other low-margin phrase changed winner on both cached passes. This is why the live path uses geometry for explicit references and gates [binary review](../godot/data/relations.json) behind indirect wording. The binary prompt alone also misclassifies unrelated phrases. Its labels agreed between cache modes on this small comparison. Cache reuse saves work. It cannot guarantee the correct interpretation.

设计参考了 [llama.cpp 的 cache_prompt 说明](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)和 [Transformers 的固定前缀预填充说明](https://huggingface.co/docs/transformers/en/kv_cache)。本地 C++ 直接调用已有 llama.cpp 库。评估参考 [Larson 等的域外输入评测](https://aclanthology.org/D19-1131/)，把闲聊、错误提议、超时、实际执行分开统计。用例为项目自编。

## Reproduce / 复测

```powershell
python benchmarks/turns.py --check
python tests/godot_integration.py --engine $engine
python benchmarks/turns.py --engine $engine --kit $kit --output new-run.json
```

The last command requires Windows and a local developer kit with `addons/gamecue_ai/native` built from this source plus a packed-layout `gamecue/bundle.json`, `intent.gguf` and `generate.gguf`. Use the [bundling guide](../docs/BUNDLING.md) and a fresh destination. The smaller Fitted Kit lacks the decoder. The script makes a temporary project and checks model digests before launch. It emits a new run, not a rewrite of historical numbers. The offline check validates recorded source fingerprints, quotas, scoring and summary data. It does not rerun inference.
