# GameCue AI 0.7 · Distillation and CPU selection / 任务蒸馏与 CPU 选型

**English** · [中文说明](#中文说明) · [Validation measurements](../examples/adaptive/measurements.json) · [Ranking](../examples/adaptive/recommendation.json)

## What changed the decision

The same two Q4 encoders scored **54/64** with a soft-label student and **49/64** with hard labels. The higher score included one wrong active suggestion. With a limit of zero the selector chose the hard-label profile. A game must still verify the target and ask for confirmation.

Run from a source checkout with Python 3.11+. The offline replay requires no Godot, PyTorch, network or model download. Choose a new output directory.

```sh
python tools/gamecue_fit/optimize.py --spec examples/fit/ferry.json --replay examples/adaptive/measurements.json --target-fps 60 --memory-mib 192 --min-accuracy 0.75 --max-wrong-active 0 --out .artifacts/choice
python tests/adaptive_fit.py
```

The report uses the existing 48 guide and 16 answer **validation** cases from [the ferry recipe](../examples/fit/ferry.json), not an independent acceptance set. These examples also calibrate margins. Each configuration received two passes, giving 128 timings and 64 unique cases. Any failure on either pass marks a case incorrect. A wrong active control proposal is counted once per case, including an incorrect destination. No proposal was executed. The [probe](../tools/gamecue_fit/adaptive_probe.gd) starts an isolated headless scene and calls the Godot client. CPU inference used two threads per encoder, a 16 ms deadline and Godot 4.8 stable on Windows x64.

| Encoder / 编码器 | Policy / 策略 | Correct / 正确 | Wrong active / 错误主动提议 | Two votes / 双票样本 | P95 wall / 端到端 ms | P95 worker / 工作线程 ms | Peak RSS / 峰值 MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BGE zh Q4 | auto | 51 | 1 | 0 | 6.934 | 1.935 | 137.2 |
| BGE en Q4 | auto | 30 | 0 | 0 | 6.928 | 4.188 | 140.7 |
| BGE zh Q8 | auto | 43 | 1 | 0 | 6.933 | 2.315 | 136.1 |
| BGE en Q8 | auto | 30 | 0 | 0 | 6.931 | 3.857 | 147.2 |
| zh + en Q4 | auto, hard labels | **49** | **0** | 0 | 6.931 | 3.830 | 161.6 |
| zh + en Q4 | auto | **54** | 1 | 0 | 6.936 | 3.084 | 163.0 |
| zh + en Q4 | review | 51 | 1 | 98 | 6.931 | 4.328 | 163.2 |
| zh + en Q8 | auto | 48 | 1 | 0 | 6.928 | 3.470 | 166.0 |
| zh + en Q8 | review | 47 | 1 | 98 | 6.932 | 4.452 | 166.7 |

Q4 denotes Q4_K_M, Q8 denotes Q8_0. All rows except the hard baseline used the built-in neighborhood teacher with a 0.25 mix. The Chinese and English BGE Small v1.5 encoders are from the [development roster](../tools/gamecue_fit/sources.json). The locked Qwen acceptance encoder was excluded. A routed pair can choose one encoder per language. Only the explicit review runs produced two votes here. Thirty control samples per configuration halted before encoding.

**Timing scope.** Wall time includes the await in the client. Worker time excludes cases without a worker sample. P95 uses nearest rank. Headless frame intervals include scheduling and idle time. Startup is Godot ticks to specialist readiness, excluding editor import. Peak RSS samples the process high-water mark every 15 ms on Windows or Linux. It includes engine and native allocations and may miss the end of the process. Unsupported RSS is recorded as null. System load, hardware and runtime builds can change these numbers. Validate the rendered game separately.

## Train a student

Use [fit.py](../tools/gamecue_fit/fit.py) to validate the normal game recipe. The two request files serve different purposes.

```sh
python tools/gamecue_fit/fit.py inspect --spec examples/fit/ferry.json
python tools/gamecue_fit/distill.py teacher-request --spec examples/fit/ferry.json --out teacher-request.json
python tools/gamecue_fit/fit.py vector-request --spec examples/fit/ferry.json --out encoder-request.json
```

1. Give only the training request to an approved local teacher. It contains task IDs, permitted labels and training cases without answer keys. Prepare one JSON object with `schema` 1, the request's `batchSha256`, and `probabilities[taskId][caseId][labelId]`. Cover all labels, including fallback, with finite probabilities summing to one. These keys and IDs must match exactly. Review the outputs and set `reviewed` to true only after review. A flag cannot verify that review happened. The CLI never connects to a teacher service.
2. Run a frozen encoder on the ordered encoder request containing training and validation text. Return schema 1 with `batchSha256` copied from that request, `modelSha256` of the actual encoder bytes, measured positive integer `p95Us`, and `vectors` as an array of equal-width rows of 1–2048 finite values. Supply one `--vectors` per encoder, up to five. Keep the model order fixed.
3. Fit a hard baseline and compare it with the reviewed student. Without `--teacher`, a positive mix uses the seven nearest *other* training points as a local teacher, with cosine softmax temperature 0.05. This path is quadratic and capped at 2,048 training rows per task. No large teacher model ran in the published experiment.

```sh
python tools/gamecue_fit/distill.py fit --spec examples/fit/ferry.json --vectors vectors.json --mix 0 --out baseline.json
python tools/gamecue_fit/distill.py fit --spec examples/fit/ferry.json --vectors vectors.json --teacher reviewed.json --mix 0.25 --out student.json
```

The [trainer](../tools/gamecue_fit/distill.py) blends at most 50% teacher probability with game-owned labels. It fits weighted centroids on normalized vectors, expands squared distance into a linear classifier and quantizes each row to signed int8 with its own scale. It exports the standard direct, gate and target heads. Fallback cases cannot enter target training. Calibration uses exported heads and validation data. Encoder weights remain frozen. The JSON profile requires the matching encoders.

## Profile on this machine

Use the trusted Godot executable, the project's matching native CPU runtime directory and approved local GGUFs. On Windows select the main executable so RSS measures the engine process. Set the shell variables below to those paths. Q4 and Q8 encoder weights can come from the [existing quantization workflow](SPECIALIZATION.md). The profiler reads preselected files, preserves them and does not redistribute them.

```sh
python tools/gamecue_fit/optimize.py --spec examples/fit/ferry.json --engine "$GODOT" --runtime "$RUNTIME" --model zh4 "$ZH4" --model en4 "$EN4" --model zh8 "$ZH8" --model en8 "$EN8" --candidate zh4 auto 0.25 zh4 --candidate en4 auto 0.25 en4 --candidate zh8 auto 0.25 zh8 --candidate en8 auto 0.25 en8 --candidate hard auto 0 zh4,en4 --candidate pair auto 0.25 zh4,en4 --candidate check review 0.25 zh4,en4 --candidate pair8 auto 0.25 zh8,en8 --candidate check8 review 0.25 zh8,en8 --threads 2 --repeat 2 --budget-ms 16 --target-fps 60 --memory-mib 192 --out .artifacts/profile
```

Every `--candidate` names the configuration, mode, teacher mix and ordered encoder IDs. Omit candidates to measure each model separately. Use `--teacher reviewed.json` to supply reviewed distributions. The selector rejects candidates with unstable decisions, missed deadlines, excessive P95 wall or frame time, or failed accuracy, error, memory or optional `--max-load-ms` limits. Within the viable set it minimizes wrong active proposals, then prefers more correct cases, fewer model bytes and lower wall P95.

- `measurements.json` holds raw validation responses and timings. Keep it private if IDs identify players.
- `recommendation.json` records all reasons. `selected: null` means keep the fallback. An offline replay reranks evidence only. A successful live selection also writes `profile.json`. Verify `profileSha256` and ordered `models` hashes before installing with the [specialist bundle](SPECIALIZATION.md). Preserve the license and notices for each runtime and weight.
- With that profile installed, call `await GameCueAI.specialize(request, selected.mode, int(selected.budgetMs))`. A `calibration[taskId][language].reliability` value is the group statistic `(correct + 1) / (n + 2)`. It cannot serve as an individual vote score.

For a time-limited [adaptive review](../godot/demo/adaptive_session.gd), apply the selected budget only when the task and environment match. Use `planner.decide(text, context, {"budget_us": int(selected.budgetMs) * 1000})`. When it requests `review`, pass independently calibrated evidence for that same target to `planner.finish(ticket, live_context, votes, thresholds)`. A ferry destination does not validate an umbrella. If the task lacks a matching reviewer, pass empty votes to get clarification. Recheck the current ticket, object and permissions before any confirmed action.

## 中文说明

**先看选型结果。** 上表的中英文 Q4 自动路由加入软标签后，正确数从 49 上升到 54，但多出一次错误主动提议。把这项上限设为 0，工具会选 49/64 的硬标签基线。双模型显式复核实际有 98 次双票，正确数为 51，仍有一次错误主动提议。误提议不会在测试里执行。

**怎样复算。** 从仓库根目录运行本页第一组命令。只需 Python 3.11 或更新版本。程序核对场景、训练集和验证集，按原始逐次响应重新排名。此次使用北湾渡口原有的 48 条带路验证和 16 条问答验证，每种配置各回放两轮。两轮共 128 次计时，正确率分母仍为 64。一条用例任一轮出错就计错。验证集也参与校准，因此不能当作独立新题成绩。

**怎样特化。** 先运行上面的 `teacher-request` 和 `vector-request`。前者只提供训练文本、允许的标签和编号，供获准使用的本地教师生成软标签。人工核对每条分布，总和为 1，确认后才将 `reviewed` 设为真。后者提供训练和验证输入，供冻结编码器按原序返回向量。两份响应各自绑定请求摘要。工具不上传数据，也不下载模型。

使用 `--mix 0` 建立硬标签基线，再用 `--teacher reviewed.json --mix 0.25` 对比。教师权重最多为一半。没有指定外部教师时，程序用其他训练样本中最近的七个邻居产生软标签。公开实验采用此方式，尚未实跑大型生成模型做教师。学生对加权类别中心拟合，量化后输出可直接载入的三组 int8 任务头，仍需搭配原编码器使用。

**怎样上机。** 将前面的 Godot、运行库和四个 GGUF 路径换成本机文件。可用已有量化流程生成不同精度的模型。运行 `optimize.py` 会在临时空工程逐组测试，比较模型响应、工作线程、无头帧间隔、启动耗时和进程峰值内存。Windows 应使用主程序。无头帧间隔包含等待和调度，正式游戏的帧率需另做实景测试。候选出现超时、结果不稳定、超过错误或资源上限时会被排除。指定内存上限却缺少进程内存证据时同样排除。

若 `selected` 为空，保留预写回退。实机选型成功才输出新的档案。按顺序核对模型摘要和档案摘要后再接入。分任务、分语言的可靠度统计不能作为单句置信度。只在任务和环境匹配时把预算传给实时策略，复核还需要针对该动作独立校准的证据。没有相符专家就澄清，最终由游戏核验目标并决定是否执行。
