# When does review help? / 多模型复核什么时候有用？

**GameCue AI 0.4 preview · 13 December 2026 · Windows x64**

LSM · [Raw outcomes](results/2026-12-13-specialists/decisions.csv) · [Training](results/2026-12-13-specialists/training.json) · [Metrics](results/2026-12-13-specialists/evaluation.json)

![Correct decisions, omissions, false active suggestions, total error rate and wall-clock p95](results/2026-12-13-specialists/specialists.svg)

## What we measured / 测量口径

One synthetic ferry scene, two languages. There were 112 training examples and 48 validation examples for the guide, 80 and 16 for answers. [72 new guide requests](guide-v4-test.json) were frozen in `9938730` and [32 new questions](answers-v4-test.json) in `c873960`. These developer-written cases were withheld from gradient updates and threshold selection. The authors knew the scene and test wording while writing the scene-specific guards. This is a local engineering check, with no independent player study. The test wording is now public.

开发者编写的中英文样例集中在渡口一个场景。新测试集没有用于训练参数和选择阈值。场景规则由了解题目的开发者编写，不能视为独立第三方盲评。下次修改请另留一组新口令，当前数据只用于复现。

The paired run used revision `b14b9f4`. Two BGE Small v1.5 encoders were selected from local F16 inputs after calibration. The Chinese model used Q4_K_M and English used Q8_0. They occupied 17,712,864 and 36,413,728 bytes. Each used two CPU threads. Godot 4.8 ran headless on Windows 11 x64 with llama.cpp b13171 and an AMD Ryzen 9 9950X3D2. PyTorch trained three int8-exported classification heads per task and encoder using an RTX 5090. The run recorded 18.016 seconds through fitting and kit assembly, excluding imports, downloads and final test replay. The encoders retained their original parameters. Player inference used the CPU.

- **Cosine** uses the first selected encoder with the existing matcher. Guide thresholds are 0.55 and 0.05, question thresholds 0.60 and 0.10. This is a contemporaneous baseline using the selected weights. **+ Guard** adds only the scene's block phrases. The two baselines use their regular client timeout.
- **Fast** picks one fitted model according to the task and language. **Auto** adds a low-confidence check where validation supported it. **Vote** asks both in parallel and waits on disagreement. **Review** additionally checks whether the input should trigger a response and which target it supports, with a corroborated lead decision allowed to break a tie.
- All four fitted modes use a 16 ms budget. The separate 60/120 FPS test below shows why a fixed deadline can fail in a real frame loop. No free-form generation, assets, navigation or physics are timed in these figures.

每条样例的第一轮计入正确率，三轮均计入延迟。动作 72 × 6 × 3，问答 32 × 5 × 3，共 1,776 次。中位数按通常定义，P95 采用最近秩。游戏收到回复的时间包含工作线程、调度和回调，不含启动、载入模型和实际移动。基准行为沿用原客户端超时，四个特化模式固定 16 毫秒。

## Which errors matter? / 错误分类

A miss is fallback when a particular active ID was expected. A wrong active result can be a non-fallback decision when fallback was expected or a different target on an active request. The error rate uses all distinct requests in the task. False activation rates use only the negative subset. The guide has 40 move requests and 32 negatives. The answer set has 24 in-scope and eight unsupported questions.

| First run | Result | Interpretation |
| --- | --- | --- |
| Guide, Fast | 67/72 correct, 5 misses, 0 false activations out of 32 negatives | No wrong target was proposed. A zero count on this small set does not establish a zero risk. |
| Guide, Auto | 66/72, 5 misses, 1 false activation | “What's the name of that lodge?” became a trip to the inn. A secondary check on the same encoder overruled a safe fallback. |
| Guide, Vote → Review | 50 → 66 correct | The models disagreed on 20 requests and agreed on two errors. Review fixed 16 missed actions. |
| Answers, Fast | 29/32 correct, one miss, two wrong active answers | Two of eight unsupported questions were answered with unrelated facts. |
| Answers, Vote → Review | 26 → 29 correct | Review fixed five decisions and spoiled two. |

In the first pass, Auto checked only `blind-049` and `blind-063` twice, both on one encoder. It did not invoke a second encoder on these 104 inputs. Vote and Review used both models for unblocked requests. Review reuses the embeddings with separately trained acceptance and target heads. The two checks share features and can make correlated errors.

自动模式首轮仅复核两条口令，均只使用原模型。询问旅馆名称时，原判断为停步，同一模型的二次检查将它改成了去客栈。并行投票和复核两种模式才是真正的双模型对照。复核共用中间向量，两个结果并非相互独立。

**Fast is the sample's default.** This choice was made after comparing these results. It needs confirmation on a new test set. A correct answer here means a matching route ID. A wrong guide choice means a wrong proposal. The updated demo never executes a typed direction without a separate button press.

快速模式在这一组口令上表现最好，因此用作示例默认值。这是看过结果后的产品选择。问答只统计路由 ID 命中，不代表自由对话的真实性。三轮复测用于观察时延与漂移，不增加独立样本数。带路只统计建议，点击按钮才会出发。两个模型同意时仍可能一起答错。

The 30 inputs formerly held out in 0.3.0 were separately [replayed as regression cases](results/2026-12-13-specialists/regression.csv). Fast matched 27, missed three moves, and proposed no false actions. The phrase “Who runs that hotel?” was stopped by a rule. The earlier run matched 23 with six misses and one false move. These are known cases and the model configurations differ.

## Frame pacing / 帧率与响应

[480 calls](results/2026-12-13-specialists/cadence.csv) · [Summary](results/2026-12-13-specialists/cadence.json) · [Runner](cadence.py)

The same short **training** phrase “Walk toward the ferry” was used to isolate timing. Godot ran headless with `--max-fps` at 60 and 120. Each group contains 40 calls. This experiment used a rebuilt pair with the later callback and frame-policy changes. It measures scheduling, not generalization.

| Cap | Fixed 16 ms | Adaptive, uncached | Immediate repeat, cached |
| --- | --- | --- | --- |
| 60 FPS | 40 timeouts | 40/40 correct, p95 16.71 ms | 40/40 hits, p95 0.159 ms |
| 120 FPS | 40/40 correct | 40/40 correct, p95 8.371 ms | 40/40 hits, p95 0.244 ms |

Adaptive scheduling allows roughly two frames. The engine often delivers the result on the next frame. The repeat case consumes a cached ID. No predicted action was accepted late in this run. These measurements exclude rendering load, a real controller and mobile hardware.

同一句已知口令只用来测调度。60 FPS 下单帧约 16.67 毫秒，固定 16 毫秒会提前放弃。示例给回调预留两帧，正常约一帧收到结果。重复命中的亚毫秒数据来自短期缓存。真实关卡的渲染、脚本和设备负载可能改变结果。

## One model at a time / 跨模型验收

![Per-encoder comparison, including skipped work](results/2026-12-13-specialists/transfer.svg)

The [protocol](transfer.lock.json) at `d589b46` locked 33 inputs, including the [model revisions and checksums](../tools/gamecue_fit/sources.json). BGE zh, BGE en and Nomic v1.5 were development inputs. Qwen3-Embedding-0.6B was the held-out encoder. Each model starts from its own F16 file, uses the same two quantization candidates, trains **new heads** on the same 192 training examples and uses the same 64 validation examples. This tests a recipe across encoders. It neither transfers the old weights of the classifier nor introduces a new player population. Fast was selected as the headline mode before the fourth run. Each budget runs once. The second budget reuses the first profile.

| Single encoder | Pool / quantization | 16 ms guide · QA | 250 ms guide · QA | Wrong active at 250 ms, guide · QA | Slower task p95, 250 ms |
| --- | --- | --- | --- | --- | --- |
| [BGE Small zh](results/2026-12-13-specialists/transfer/zh/frame/training.json) | CLS · Q4_K_M | 65/72 · 29/32 | 65/72 · 29/32 | 0 · 2 | 6.882 ms |
| [BGE Small en](results/2026-12-13-specialists/transfer/en/frame/training.json) | CLS · Q8_0 | 54/72 · 23/32 | 54/72 · 23/32 | 2 · 8 | 6.885 ms |
| [Nomic v1.5](results/2026-12-13-specialists/transfer/nomic/frame/training.json) | mean · Q4_K_M | 51/72 · 22/32 | 51/72 · 22/32 | 3 · 9 | 13.782 ms |
| [Qwen3 0.6B](results/2026-12-13-specialists/transfer/heldout/frame/training.json) | last · Q4_K_M | 32/72 · 8/32 | 64/72 · 29/32 | 0 · 3 | 27.578 ms |

For Qwen3 at [16 ms](results/2026-12-13-specialists/transfer/heldout/frame/decisions.csv), rules stopped 24 commands. The estimated native cost of 23.056 ms made the client skip 48 commands and 32 questions. All 40 matches were correct fallback decisions. **No Fast inference completed at this deadline.** At [250 ms](results/2026-12-13-specialists/transfer/heldout/relaxed/decisions.csv) it missed eight moves and returned three wrong answers. The test used generic input without tuning prefixes for a specific encoder.

固定三份研发权重、两类研发架构，第四份 Qwen3 独立验收。每个编码器都用同一配方重训分类器，题目相同。向量池化覆盖首位、均值、末令牌。Qwen3 在 16 毫秒内没有一次完成 Fast 推理，命中的 40 条都是应该回退的请求。放宽预算后命中 93/104。能接入的模型未必适合当前帧预算。

## Duplicate work / 同帧请求合并

[720 callbacks](results/2026-12-13-specialists/burst.jsonl) · [Summary](results/2026-12-13-specialists/burst.json) · [Runner](burst.py)

At revision `18605d8`, 20 trials per cell rotated four workloads at each FPS cap. No previous response was cached. Each caller had a 100 ms budget. The guide column measures **the whole group**, from the first submission to the last callback. The question column times one call. Both used known phrases and the rebuilt two-thread kit. The model and classifier hashes matched the paired experiment. Four measured cost arrays in the profile differed between builds.

| Cap | 8 serial calls | 8 concurrent callers, same input | Fare question, model | Exact authored line |
| --- | --- | --- | --- | --- |
| 60 FPS, p95 | 133.374 ms | 16.781 ms | 16.461 ms | 0.061 ms |
| 120 FPS, p95 | 66.692 ms | 8.508 ms | 8.360 ms | 0.089 ms |

Each of 40 shared groups produced one worker report and seven projected results with distinct revisions. No invalid, timed-out or late active results were observed. The scripted answer uses the game's own dictionary. These timings say nothing about the speed of eight different inferences.

合并只适用于同一角色、内容、状态、模式与预算相同的请求。这里测的是八个调用方等待同一个答案的时间。修改文字之后重新判断。预写问答直接查表，不进入模型准确率统计。

[CPU budgets, GPU training schedules and worst cases / CPU 分档、GPU 训练节奏与最慢情况](RESOURCES.md) · [Motion playback and import errors / 逐帧播放与拟合误差](../docs/MOTION.md)

## Runtime follow-up / 运行时复测

[All 592 calls](results/2026-12-13-specialists/live/decisions.csv) · [Metrics](results/2026-12-13-specialists/live/evaluation.json) · [2,080 CPU-limited calls](results/2026-12-13-specialists/live/limits.jsonl) · [CPU summary](results/2026-12-13-specialists/live/limits.json)

The top figure preserves the earlier 16 ms experiment. This later run used one thread per encoder, 34 ms, one pass and the same 104 cases. The rebuilt profile matched the original apart from the timing estimates. The client now refuses to promote a single encoder's fallback to movement solely on a second head from the same vector. The native CPU runtime can also interrupt a worker when its budget expires. This is a regression check after inspecting errors. It provides no new blind sample or isolated estimate of speedup.

| Mode | Guide correct | False moves / negatives | Missed moves | Guide p95 | QA correct | Wrong active answers | QA p95 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Fast | 67/72 | 0/32 | 5/40 | 6.722 ms | 29/32 | 2 | 6.879 ms |
| Auto | 67/72 | 0/32 | 5/40 | 6.888 ms | 29/32 | 2 | 6.887 ms |

Compared with the first Auto pass above, the only changed ID was `blind-063`. The second head suggested the inn, but Auto kept the original wait decision. The same question still misled cosine and guarded cosine. They proposed movement on 9/32 and 4/32 negative requests respectively.

旧图保留原来 16 毫秒实验。后续每个编码器一个线程，预算 34 毫秒，重复使用同一组题。自动模式从 66/72 变为 67/72。唯一变化是询问旅馆名称时继续停步。问答仍有两条错答、一条漏答。这里的回调时间来自无帧率上限的回放，不能直接当作渲染场景内的响应时间。

**Closed inn replay.** Godot consumed the 72 recorded Auto results with the inn marked locked. The 20 pier requests gave previews. Of 20 inn requests, 15 reported the blocked inn and five yielded no suggestion. The 32 negatives gave no suggestion. No request was redirected. Recognition of the intended inn was 75%, short of a proposed 85% target. This checks the world gate after inference. It does not simulate a blocked path after walking starts.

关门回放中有 20 条码头预览、15 条客栈受阻、37 条无建议。没有改送其他目标，仍漏掉五条客栈请求。可用 Godot 4.8 执行 `python benchmarks/compare.py --check --engine $engine`，无需下载权重。回放还检查了过期版本、替换目标与未知权限。

## Reproduce / 复核

Run from the source checkout or the unpacked benchmark archive with Python 3.11+. The check recomputes the paired-run scores, percentiles and chart without downloading any weights.

```powershell
python benchmarks/compare.py --check
python benchmarks/run_locked.py --check
python benchmarks/resource_report.py --check
python benchmarks/motion.py --check
```

To replay the model comparison with the original client and original weights, set paths to verified local files. Use one new output directory shared by all four runs. The launcher refuses to replace an existing result. The frozen client is staged in a temporary directory, separate from the current game.

```powershell
foreach ($role in 'zh','en','nomic','heldout') {
    python benchmarks/run_locked.py --role $role --engine $engine --models $models --runtime $runtime --quantizer $quantizer --out .artifacts/transfer-new
    if ($LASTEXITCODE -ne 0) { break }
}
python benchmarks/burst.py --engine $engine --kit $kit --out .artifacts/new-burst
```

To rerun inference, use the [fitting guide](../docs/SPECIALIZATION.md), then run `python benchmarks/cadence.py --engine $engine --kit .artifacts/fit-run/kit --out .artifacts/new-cadence`. Preserve hashes and raw rows for new measurements. Do not overwrite the published snapshot.
